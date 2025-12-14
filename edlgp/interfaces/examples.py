"""
Example implementations showing how to create concrete operators.

This file demonstrates the patterns for implementing different operator types.
Use these as templates when creating actual concrete operators.
"""

from edlgp.interfaces.node import (
    GPNode, NodeType, NodeOutput, TerminalNode, FunctionNode
)
from edlgp.interfaces.operators import (
    FilterOperator, FeatureExtractorOperator, ClassificationOperator
)
import numpy as np
import cv2


# =============================================================================
# EXAMPLE 1: Terminal Node - Image Channel Input
# =============================================================================

class GrayChannelTerminal(TerminalNode):
    """
    Terminal node that provides grayscale channel of input image.
    
    This is a leaf node with no children. It extracts the grayscale
    version of the input image.
    """
    
    def __init__(self):
        super().__init__(
            node_type=NodeType.INPUT,
            output_type=NodeOutput.IMAGE,
            name="Gray"
        )
    
    def evaluate(self, image: np.ndarray) -> np.ndarray:
        """
        Return grayscale image.
        
        Args:
            image: Input image (can be grayscale or color)
        
        Returns:
            Grayscale image as 2D numpy array
        """
        if len(image.shape) == 2:
            # Already grayscale
            return image.astype(np.float32) / 255.0
        else:
            # Color image - convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            return gray.astype(np.float32) / 255.0
    
    def copy(self) -> 'GrayChannelTerminal':
        """Create a copy of this node."""
        return GrayChannelTerminal()


# =============================================================================
# EXAMPLE 2: Simple Filter Operator - Gaussian Filter
# =============================================================================

class GaussianFilterOperator(FilterOperator):
    """
    Applies Gaussian filtering to an image.
    
    Parameters:
    - sigma: Standard deviation of the Gaussian kernel (range: [1, 3])
    """
    
    def __init__(self, sigma: float = 1.0):
        super().__init__(
            name="Gau",
            arity=1,
            supports_channels=['gray', 'red', 'green', 'blue']
        )
        self.set_parameter('sigma', sigma)
    
    def evaluate(self, input_data: np.ndarray) -> np.ndarray:
        """
        Apply Gaussian filter to input image.
        
        Args:
            input_data: Input image (2D or 3D numpy array)
        
        Returns:
            Filtered image
        """
        # Evaluate child to get input image
        if len(self.children) != 1:
            raise ValueError("GaussianFilterOperator expects exactly 1 child")
        
        image = self.children[0].evaluate(input_data)
        
        # Get sigma parameter
        sigma = self.get_parameter('sigma', 1.0)
        
        # Apply Gaussian blur
        # Convert to uint8 for OpenCV processing
        image_uint8 = (image * 255).astype(np.uint8)
        filtered = cv2.GaussianBlur(image_uint8, (5, 5), sigma)
        
        # Convert back to float [0, 1]
        return filtered.astype(np.float32) / 255.0
    
    def validate_children(self) -> bool:
        """Check that child outputs IMAGE."""
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.IMAGE
    
    def copy(self) -> 'GaussianFilterOperator':
        """Create a copy of this node."""
        sigma = self.get_parameter('sigma', 1.0)
        new_node = GaussianFilterOperator(sigma)
        new_node.parameters = self.parameters.copy()
        return new_node


# =============================================================================
# EXAMPLE 3: Feature Extractor - HOG Features
# =============================================================================

class HOGFeatureExtractor(FeatureExtractorOperator):
    """
    Extracts HOG (Histogram of Oriented Gradients) features from an image.
    
    Output is a flattened HOG feature vector.
    """
    
    def __init__(self):
        super().__init__(
            name="HOG",
            arity=1,
            feature_dim=None  # Variable dimension depending on image size
        )
    
    def evaluate(self, input_data: np.ndarray) -> np.ndarray:
        """
        Extract HOG features from input image.
        
        Args:
            input_data: Input image (2D or 3D)
        
        Returns:
            HOG feature vector (1D numpy array)
        """
        if len(self.children) != 1:
            raise ValueError("HOGFeatureExtractor expects exactly 1 child")
        
        image = self.children[0].evaluate(input_data)
        
        # Ensure grayscale
        if len(image.shape) == 3:
            image = cv2.cvtColor((image * 255).astype(np.uint8), 
                               cv2.COLOR_BGR2GRAY)
        else:
            image = (image * 255).astype(np.uint8)
        
        # Create HOG descriptor
        hog = cv2.HOGDescriptor()
        
        # Resize to standard size for HOG
        image_resized = cv2.resize(image, (64, 128))
        
        # Compute HOG
        features = hog.compute(image_resized)
        
        return features.flatten().astype(np.float32)
    
    def validate_children(self) -> bool:
        """Check that child outputs IMAGE."""
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.IMAGE
    
    def copy(self) -> 'HOGFeatureExtractor':
        """Create a copy of this node."""
        return HOGFeatureExtractor()


# =============================================================================
# EXAMPLE 4: Classification Operator - Random Forest
# =============================================================================

class RandomForestClassifier(ClassificationOperator):
    """
    Random Forest classifier that takes features and outputs class probabilities.
    
    This operator must be trained before it can make predictions.
    """
    
    def __init__(self, n_trees: int = 100, max_depth: int = 20):
        super().__init__(
            name="RF",
            classifier_type="rf",
            n_classes=2  # Will be updated during training
        )
        self.set_parameter('n_trees', n_trees)
        self.set_parameter('max_depth', max_depth)
        
        # Sklearn Random Forest classifier (lazy import)
        self._classifier = None
    
    def evaluate(self, features: np.ndarray) -> np.ndarray:
        """
        Get class probabilities from features.
        
        Args:
            features: Input feature vector (1D numpy array)
        
        Returns:
            Class probability vector (1D numpy array)
        
        Raises:
            ValueError: If classifier hasn't been trained yet
        """
        if self._classifier is None:
            raise ValueError("RandomForestClassifier must be trained before evaluation")
        
        if len(self.children) != 1:
            raise ValueError("RandomForestClassifier expects exactly 1 child")
        
        # Evaluate child to get features
        child_features = self.children[0].evaluate(features)
        
        # Reshape if needed (must be 2D for sklearn)
        if len(child_features.shape) == 1:
            child_features = child_features.reshape(1, -1)
        
        # Get probabilities
        probabilities = self._classifier.predict_proba(child_features)[0]
        
        return probabilities.astype(np.float32)
    
    def train(self, features: np.ndarray, labels: np.ndarray) -> None:
        """
        Train the Random Forest classifier.
        
        Args:
            features: Training features (2D array: [n_samples, n_features])
            labels: Training labels (1D array: [n_samples,])
        """
        from sklearn.ensemble import RandomForestClassifier as SKRandomForest
        
        n_trees = self.get_parameter('n_trees', 100)
        max_depth = self.get_parameter('max_depth', 20)
        
        self._classifier = SKRandomForest(
            n_estimators=n_trees,
            max_depth=max_depth,
            random_state=42
        )
        
        self._classifier.fit(features, labels)
        
        # Update number of classes
        self.n_classes = len(np.unique(labels))
    
    def validate_children(self) -> bool:
        """Check that child outputs FEATURE_VECTOR."""
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.FEATURE_VECTOR
    
    def copy(self) -> 'RandomForestClassifier':
        """Create a copy of this node."""
        n_trees = self.get_parameter('n_trees', 100)
        max_depth = self.get_parameter('max_depth', 20)
        new_node = RandomForestClassifier(n_trees, max_depth)
        new_node.parameters = self.parameters.copy()
        # Note: _classifier is not copied - it needs to be retrained
        return new_node


# =============================================================================
# EXAMPLE 5: Multi-Arity Operator - Feature Concatenation
# =============================================================================

from edlgp.interfaces.operators import ConcatenationOperator

class FeatureConcatenator2(ConcatenationOperator):
    """
    Concatenates 2 feature vectors into one.
    
    Output dimension = dim(features[0]) + dim(features[1])
    """
    
    def __init__(self):
        super().__init__(
            name="Comb2",
            arity=2
        )
    
    def evaluate(self, input_data: np.ndarray) -> np.ndarray:
        """
        Concatenate 2 feature vectors.
        
        Args:
            input_data: Dummy input (features come from children)
        
        Returns:
            Concatenated feature vector
        """
        if len(self.children) != 2:
            raise ValueError("Comb2 expects exactly 2 children")
        
        # Evaluate both children
        features1 = self.children[0].evaluate(input_data)
        features2 = self.children[1].evaluate(input_data)
        
        # Ensure they are 1D
        if len(features1.shape) > 1:
            features1 = features1.flatten()
        if len(features2.shape) > 1:
            features2 = features2.flatten()
        
        # Concatenate
        concatenated = np.concatenate([features1, features2])
        
        return concatenated.astype(np.float32)
    
    def validate_children(self) -> bool:
        """Check that both children output FEATURE_VECTOR."""
        if len(self.children) != 2:
            return False
        return all(
            child.output_type == NodeOutput.FEATURE_VECTOR
            for child in self.children
        )
    
    def copy(self) -> 'FeatureConcatenator2':
        """Create a copy of this node."""
        return FeatureConcatenator2()


# =============================================================================
# USAGE EXAMPLE: Building a Simple Tree
# =============================================================================

def build_simple_example_tree():
    """
    Build a simple example tree:
    
    Gray -> GaussianFilter -> HOG -> RandomForest
    
    This is the minimal tree structure.
    """
    # Create nodes
    input_node = GrayChannelTerminal()
    filter_node = GaussianFilterOperator(sigma=1.5)
    extractor_node = HOGFeatureExtractor()
    classifier_node = RandomForestClassifier(n_trees=100)
    
    # Build tree structure bottom-up
    filter_node.add_child(input_node)
    extractor_node.add_child(filter_node)
    classifier_node.add_child(extractor_node)
    
    # Create tree
    from edlgp.interfaces import GPTree
    tree = GPTree(classifier_node)
    
    return tree


def build_complex_example_tree():
    """
    Build a more complex tree with feature concatenation:
    
         Comb2
        /     \
       HOG1   HOG2
      /         \
    Gau1       Gau2
     /           \
    Gray         Gray
    
    This shows multiple paths through the tree.
    """
    # Create terminal nodes
    gray1 = GrayChannelTerminal()
    gray2 = GrayChannelTerminal()
    
    # Create filter nodes
    gau1 = GaussianFilterOperator(sigma=1.0)
    gau2 = GaussianFilterOperator(sigma=2.0)
    
    # Create feature extractors
    hog1 = HOGFeatureExtractor()
    hog2 = HOGFeatureExtractor()
    
    # Create concatenation
    comb = FeatureConcatenator2()
    
    # Build tree
    gau1.add_child(gray1)
    gau2.add_child(gray2)
    hog1.add_child(gau1)
    hog2.add_child(gau2)
    comb.add_child(hog1)
    comb.add_child(hog2)
    
    # Create classifier
    classifier = RandomForestClassifier()
    classifier.add_child(comb)
    
    # Create tree
    from edlgp.interfaces import GPTree
    tree = GPTree(classifier)
    
    return tree


# =============================================================================
# IMPLEMENTATION PATTERNS
# =============================================================================

"""
Key patterns when implementing concrete operators:

1. ALWAYS call parent __init__ with appropriate parameters:
   - FilterOperator: arity=1 or 2, name, supports_channels
   - FeatureExtractorOperator: arity=1+, name, optional feature_dim
   - ClassificationOperator: name, classifier_type, n_classes
   - etc.

2. ALWAYS implement evaluate():
   - Call self.children[i].evaluate(input_data) to get child outputs
   - Apply your operation
   - Return output in correct type (IMAGE, FEATURE_VECTOR, CLASS_PROBABILITIES)

3. ALWAYS implement validate_children():
   - Check len(self.children) == self.arity
   - Check each child's output_type matches expected input
   - Return True only if all checks pass

4. ALWAYS implement copy():
   - Create new instance of your class
   - Copy parameters dict
   - Return the new instance
   - Note: Don't copy internal state like trained classifiers

5. For trainable operators (classifiers):
   - Implement train(features, labels) method
   - Store the trained model in self._classifier
   - Raise ValueError in evaluate() if not trained

6. Use parameters for tunable hyperparameters:
   - Store in __init__: self.set_parameter(key, value)
   - Retrieve in evaluate(): self.get_parameter(key, default)
   - This allows genetic operators to evolve parameters

7. Type safety:
   - Always check output_type in validate_children()
   - Always return correct type from evaluate()
   - Use type hints in method signatures

8. Error handling:
   - Validate arity matches in evaluate()
   - Raise clear error messages
   - Check for None classifiers before use
"""
