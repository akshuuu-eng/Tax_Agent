import os
import pickle
import numpy as np
from src.logger import logger

try:
    from sklearn.linear_model import SGDClassifier
    HAS_SKLEARN = True
except ImportError:
    SGDClassifier = None
    HAS_SKLEARN = False

# Try to use Transformers for Embeddings
try:
    from sentence_transformers import SentenceTransformer
    HAS_TRANSFORMERS = True
except ImportError:
    HAS_TRANSFORMERS = False

# Path where the "Brain" is saved
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(ROOT_DIR, "data", "model.pkl")

class TransactionClassifier:
    def __init__(self):
        # Transformer-based Feature Extractor
        if HAS_TRANSFORMERS:
            # Using a lightweight transformer model (all-MiniLM-L6-v2)
            self.transformer = SentenceTransformer('all-MiniLM-L6-v2')
        else:
            self.transformer = None
            
        self.clf = SGDClassifier(loss='log_loss', penalty='l2') if HAS_SKLEARN else None
        self.is_trained = False
        self._kb_cache = {}
        
        # --- THE 8 CORE CATEGORIES ---
        self.classes_ = [
            "BUSINESS_REV",    # Business Income
            "BUSINESS_EXP",    # Business Expense
            "SALARY",          # Form 16 Income
            "80C_INVEST",      # LIC/PPF/Tuition
            "STCG",            # Short Term Capital Gains
            "LTCG",            # Long Term Capital Gains
            "PERSONAL",        # Netflix/Swiggy
            "SELF_TRANSFER"    # Contra Entries
        ]
        
        # Load existing brain if it exists
        if HAS_SKLEARN and os.path.exists(MODEL_PATH):
            try:
                with open(MODEL_PATH, 'rb') as f:
                    self.clf, self.is_trained = pickle.load(f)
            except Exception as e:
                logger.warning(f"Could not load saved model from {MODEL_PATH}: {e}")

    def train(self, X_text_list, y_category_list):
        """Teaches the AI with new examples using Transformer embeddings."""
        if not X_text_list or not y_category_list:
            return
        if not HAS_SKLEARN or self.clf is None:
            return
        if not HAS_TRANSFORMERS or not self.transformer:
            return

        # Filter out invalid/uncategorized labels not in self.classes_
        valid_pairs = [
            (str(x), y) for x, y in zip(X_text_list, y_category_list)
            if y in self.classes_
        ]
        if not valid_pairs:
            return

        filtered_X, filtered_y = zip(*valid_pairs)

        # 1. Transform text into Transformer Embeddings
        X_vectors = self.transformer.encode(list(filtered_X))

        # 2. Feed the EMBEDDINGS into the classifier
        self.clf.partial_fit(X_vectors, list(filtered_y), classes=self.classes_)
        self.is_trained = True
        
        # Save the updated brain
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        with open(MODEL_PATH, 'wb') as f:
            # We don't pickle the transformer itself (too big), just the head
            pickle.dump((self.clf, self.is_trained), f)

    def semantic_search(self, query, knowledge_base):
        """
        Pseudo-RAG: Performs a high-dimensional similarity search 
        between the query and the knowledge base.
        """
        if not HAS_TRANSFORMERS or not self.transformer or not knowledge_base:
            return None, 0.0

        query_vec = self.transformer.encode([query])[0]
        query_norm = np.linalg.norm(query_vec)
        if query_norm == 0:
            return None, 0.0

        best_match = None
        max_sim = -1.0

        for cat, info in knowledge_base.items():
            # Combine description and keywords for a rich semantic target
            target_text = f"{info.get('description', '')} {' '.join(info.get('keywords', []))}"
            if target_text not in self._kb_cache:
                self._kb_cache[target_text] = self.transformer.encode([target_text])[0]
            target_vec = self._kb_cache[target_text]
            target_norm = np.linalg.norm(target_vec)
            if target_norm == 0:
                continue
            
            # Cosine Similarity
            sim = np.dot(query_vec, target_vec) / (query_norm * target_norm)
            
            if sim > max_sim:
                max_sim = sim
                best_match = cat
        
        return best_match, float(max_sim)

    def calculate_entropy(self, text):
        """
        Calculates the Predictor Entropy to determine classification uncertainty.
        High entropy = Low confidence.
        """
        if not self.is_trained or not HAS_SKLEARN or not HAS_TRANSFORMERS or not self.transformer:
            return 1.0
        
        X_vector = self.transformer.encode([text])
        probs = self.clf.predict_proba(X_vector)[0]
        # Shannon Entropy
        entropy = -np.sum(probs * np.log2(probs + 1e-9))
        return float(entropy)

    def predict(self, text):
        """Guesses the category using Transformer + SGD Head."""
        if not self.is_trained or not HAS_SKLEARN or not HAS_TRANSFORMERS or not self.transformer:
            return "UNCATEGORIZED", 0.0
        
        try:
            X_vector = self.transformer.encode([text])
            prediction = self.clf.predict(X_vector)[0]
            confidence = self.clf.predict_proba(X_vector).max()
            return prediction, float(confidence)
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            return "UNCATEGORIZED", 0.0
