"""Downloads model weights at image build time, so containers start without fetching them."""
import os

from .recognizer import Recognizer

if __name__ == "__main__":
    Recognizer(os.path.join(os.path.dirname(__file__), "..", "artifacts")).warmup()
    print("model weights ready")
