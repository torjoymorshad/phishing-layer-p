"""charcnn.py -- small character-level convolutional network for URL classification, NumPy only.

Architecture (Zhang et al.-style char-CNN, reduced): characters -> 32-d embedding ->
1-D convolution (kernel 5, 128 filters, ReLU) -> global max-pooling -> logistic output.
Input: first 128 characters of the raw URL string; printable ASCII 32..126 get their own
token, any other code point (e.g. zero-width or Cyrillic characters) maps to one shared
non-ASCII token, 0 is padding. Trained with Adam on binary cross-entropy, mini-batches of
128, fixed number of epochs, seeded. No external deep-learning framework is needed.
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

L, K, D, F, V = 128, 5, 32, 128, 97


def encode(urls):
    X = np.zeros((len(urls), L), dtype=np.int32)
    for i, u in enumerate(urls):
        row = [(ord(c) - 31) if 32 <= ord(c) <= 126 else 96 for c in u[:L]]
        X[i, :len(row)] = row
    return X


class CharCNN:
    def __init__(self, seed=0, epochs=6, lr=2e-3, batch=128):
        self.seed, self.epochs, self.lr, self.batch = seed, epochs, lr, batch
        r = np.random.RandomState(seed)
        self.E = (r.randn(V, D) * 0.1).astype(np.float32); self.E[0] = 0
        self.W = (r.randn(K * D, F) * np.sqrt(2.0 / (K * D))).astype(np.float32)
        self.b = np.zeros(F, np.float32)
        self.v = (r.randn(F) * np.sqrt(1.0 / F)).astype(np.float32)
        self.c = np.float32(0.0)

    def _forward(self, X):
        emb = self.E[X]                                                  # B,L,D
        cols = sliding_window_view(emb, K, axis=1)                       # B,L-K+1,D,K
        cols = cols.transpose(0, 1, 3, 2).reshape(X.shape[0], L - K + 1, K * D)
        H = cols @ self.W + self.b                                       # B,T,F
        idx = H.argmax(1)                                                # B,F
        pooled = np.maximum(np.take_along_axis(H, idx[:, None, :], 1)[:, 0, :], 0)
        z = pooled @ self.v + self.c
        return z, cols, idx, pooled

    def fit(self, urls, y):
        X = encode(urls); y = np.asarray(y, np.float32); n = len(y)
        r = np.random.RandomState(self.seed + 1)
        params = ['E', 'W', 'b', 'v', 'c']
        m = {p: np.zeros_like(getattr(self, p)) for p in params}; s = {p: np.zeros_like(getattr(self, p)) for p in params}
        t = 0; b1, b2, eps = 0.9, 0.999, 1e-8
        for ep in range(self.epochs):
            order = r.permutation(n)
            for st in range(0, n, self.batch):
                bi = order[st:st + self.batch]; Xb, yb = X[bi], y[bi]; B = len(bi)
                z, cols, idx, pooled = self._forward(Xb)
                p = 1 / (1 + np.exp(-np.clip(z, -30, 30)))
                dz = ((p - yb) / B).astype(np.float32)
                g = {'v': pooled.T @ dz, 'c': np.float32(dz.sum())}
                dpool = np.outer(dz, self.v) * (pooled > 0)              # B,F
                csel = np.take_along_axis(cols, idx[:, :, None], 1)      # B,F,KD
                g['W'] = np.einsum('bfk,bf->kf', csel, dpool)
                g['b'] = dpool.sum(0)
                dcs = dpool[:, :, None] * self.W.T[None]                 # B,F,KD
                dcs = dcs.reshape(B, F, K, D)
                dE = np.zeros_like(self.E)
                for j in range(K):
                    tok = np.take_along_axis(Xb, idx + j, 1)             # B,F
                    np.add.at(dE, tok.ravel(), dcs[:, :, j, :].reshape(-1, D))
                dE[0] = 0; g['E'] = dE
                t += 1
                for pn in params:
                    m[pn] = b1 * m[pn] + (1 - b1) * g[pn]; s[pn] = b2 * s[pn] + (1 - b2) * g[pn] ** 2
                    upd = self.lr * (m[pn] / (1 - b1 ** t)) / (np.sqrt(s[pn] / (1 - b2 ** t)) + eps)
                    setattr(self, pn, (getattr(self, pn) - upd).astype(np.float32))
                self.E[0] = 0
        return self

    def predict_proba(self, urls):
        X = encode(urls); out = []
        for st in range(0, len(X), 1024):
            z = self._forward(X[st:st + 1024])[0]; out.append(1 / (1 + np.exp(-np.clip(z, -30, 30))))
        p = np.concatenate(out) if out else np.zeros(0)
        return np.stack([1 - p, p], 1)

    def predict(self, urls):
        return (self.predict_proba(urls)[:, 1] >= 0.5).astype(int)
