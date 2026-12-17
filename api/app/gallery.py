"""The enrolment gallery: one averaged face vector (centroid) per person.

Step 4 of the pipeline lives here: compare each face with every centroid,
keep the best, and name it only if the similarity clears the threshold.

This version keeps the gallery in memory, seeded from gallery.npz. Enrolments
made through the API are lost when the container restarts; the PostgreSQL +
pgvector version replaces this class without changing its methods.
"""
import threading

import numpy as np

from .recognizer import unit


class Gallery:
    def __init__(self, names, centroids):
        self._lock = threading.Lock()
        self.names = [str(n) for n in names]
        self.C = unit(centroids)

    @classmethod
    def from_npz(cls, path):
        g = np.load(path)
        return cls(g["names"], g["centroids"])

    def __len__(self):
        return len(self.names)

    def match(self, E, threshold):
        """For each face vector: (name or None, best similarity)."""
        if len(E) == 0:
            return []
        with self._lock:
            sims = E @ self.C.T              # cosine similarity to every enrolled person
            names = list(self.names)
        best = sims.argmax(1)
        return [(names[b] if sims[i, b] >= threshold else None, float(sims[i, b]))
                for i, b in enumerate(best)]

    def enroll(self, name, vectors):
        """Add or replace a person with the average of their face vectors."""
        centroid = unit(np.mean(vectors, axis=0))
        with self._lock:
            if name in self.names:
                self.C[self.names.index(name)] = centroid
            else:
                self.names.append(name)
                self.C = np.vstack([self.C, centroid[None]])
