"""CPU-native GRU sequence world model trained from scratch via BPTT."""
import numpy as np


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -15.0, 15.0)))


class GRUWorldModel:
    """Single-layer GRU mapping 8 hourly shift feature vectors to 4-dim next states."""

    def __init__(self, in_dim: int = 7, hidden: int = 16, out_dim: int = 4, seed: int = 42):
        rng = np.random.default_rng(seed)
        s_in = np.sqrt(1.0 / (in_dim + hidden))
        self.in_dim = in_dim
        self.hidden = hidden
        self.out_dim = out_dim
        self.wz = (rng.standard_normal((in_dim + hidden, hidden)) * s_in).astype(np.float64)
        self.bz = np.zeros(hidden)
        self.wr = (rng.standard_normal((in_dim + hidden, hidden)) * s_in).astype(np.float64)
        self.br = np.zeros(hidden)
        self.wh = (rng.standard_normal((in_dim + hidden, hidden)) * s_in).astype(np.float64)
        self.bh = np.zeros(hidden)
        self.wo = (rng.standard_normal((hidden, out_dim)) * np.sqrt(1.0 / hidden)).astype(np.float64)
        self.bo = np.zeros(out_dim)
        self._x_mean = np.zeros(in_dim)
        self._x_std = np.ones(in_dim)
        self._y_scale = np.ones(out_dim)

    def _params(self):
        return [self.wz, self.bz, self.wr, self.br, self.wh, self.bh, self.wo, self.bo]

    def _forward_seq(self, x_seq: np.ndarray):
        """x_seq shape: (batch, T, in_dim)."""
        b, t_steps, _ = x_seq.shape
        h = np.zeros((b, self.hidden))
        cache = []
        preds = np.zeros((b, t_steps, self.out_dim))
        for t in range(t_steps):
            xt = x_seq[:, t, :]
            concat = np.concatenate([xt, h], axis=1)
            z = _sigmoid(concat @ self.wz + self.bz)
            r = _sigmoid(concat @ self.wr + self.br)
            concat_r = np.concatenate([xt, r * h], axis=1)
            h_tilde = np.tanh(concat_r @ self.wh + self.bh)
            h_next = (1.0 - z) * h + z * h_tilde
            y = h_next @ self.wo + self.bo
            preds[:, t, :] = y
            cache.append((xt, h, concat, z, r, concat_r, h_tilde, h_next))
            h = h_next
        return preds, cache

    def fit(self, x_seq: np.ndarray, y_seq: np.ndarray, epochs: int = 35, lr: float = 8e-3) -> "GRUWorldModel":
        self._x_mean = x_seq.mean(axis=(0, 1))
        self._x_std = np.where(x_seq.std(axis=(0, 1)) > 1e-6, x_seq.std(axis=(0, 1)), 1.0)
        self._y_scale = np.maximum(1.0, np.abs(y_seq).max(axis=(0, 1)))
        xn = (x_seq - self._x_mean) / self._x_std
        yn = y_seq / self._y_scale

        m = [np.zeros_like(p) for p in self._params()]
        v = [np.zeros_like(p) for p in self._params()]
        step = 0
        b, t_steps, _ = xn.shape
        for _ in range(epochs):
            preds, cache = self._forward_seq(xn)
            diff = (preds - yn) / (b * t_steps)
            grads = [np.zeros_like(p) for p in self._params()]
            dh_next = np.zeros((b, self.hidden))
            for t in reversed(range(t_steps)):
                xt, h_prev, concat, z, r, concat_r, h_tilde, h_curr = cache[t]
                dy = diff[:, t, :]
                grads[6] += h_curr.T @ dy
                grads[7] += dy.sum(axis=0)
                dh = dy @ self.wo.T + dh_next

                dh_tilde = dh * z * (1.0 - h_tilde * h_tilde)
                grads[4] += concat_r.T @ dh_tilde
                grads[5] += dh_tilde.sum(axis=0)
                d_concat_r = dh_tilde @ self.wh.T
                d_rh = d_concat_r[:, self.in_dim :]

                dr = d_rh * h_prev * r * (1.0 - r)
                grads[2] += concat.T @ dr
                grads[3] += dr.sum(axis=0)

                dz = dh * (h_tilde - h_prev) * z * (1.0 - z)
                grads[0] += concat.T @ dz
                grads[1] += dz.sum(axis=0)

                dh_next = (
                    dh * (1.0 - z)
                    + d_rh * r
                    + (dz @ self.wz.T)[:, self.in_dim :]
                    + (dr @ self.wr.T)[:, self.in_dim :]
                )
            step += 1
            for i, (p, g) in enumerate(zip(self._params(), grads)):
                g = np.clip(g, -3.0, 3.0)
                m[i] = 0.9 * m[i] + 0.1 * g
                v[i] = 0.999 * v[i] + 0.001 * (g * g)
                m_hat = m[i] / (1.0 - 0.9**step)
                v_hat = v[i] / (1.0 - 0.999**step)
                p -= lr * m_hat / (np.sqrt(v_hat) + 1e-8)
        return self

    def predict(self, x_seq: np.ndarray) -> np.ndarray:
        xn = (x_seq - self._x_mean) / self._x_std
        preds, _ = self._forward_seq(xn)
        return np.maximum(0.0, preds * self._y_scale)
