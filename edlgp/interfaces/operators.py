"""
Operator interface and abstract base classes for different node types.

Each operator category corresponds to a conceptual layer in the GP tree.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Union, Tuple
import numpy as np
from .node import GPNode, NodeType, NodeOutput, FunctionNode, TerminalNode


# ============================================================================
# FILTER OPERATORS (Image Filtering Layer)
# ============================================================================

class FilterOperator(FunctionNode):
    """
    Abstract base class for image filtering operators.
    
    Filter operators take an image (2D or 3D numpy array) as input
    and produce a filtered image of the same or reduced dimensions.
    
    These correspond to the IMAGE_FILTERING conceptual layer.
    
    Examples:
        - Mean, Median, Min, Max filters
        - Gaussian, Laplacian, LoG, Sobel filters
        - Gabor, LBP, HOG filters
        - Max pooling operations
    """
    
    def __init__(
        self,
        name: str,
        arity: int = 1,
        supports_channels: List[str] = None,
    ):
        """
        Initialize a filter operator.
        
        Args:
            name: Name of the operator
            arity: Number of input images expected (default 1)
            supports_channels: List of supported channel types
                              (e.g., ['gray', 'red', 'green', 'blue'])
        """
        super().__init__(
            node_type=NodeType.IMAGE_FILTERING,
            output_type=NodeOutput.IMAGE,
            arity=arity,
            name=name,
        )
        self.supports_channels = supports_channels or ['gray']
    
    @abstractmethod
    def evaluate(self, image: Union[np.ndarray, List[np.ndarray]]) -> np.ndarray:
        """
        Apply the filter to the input image(s).
        
        Args:
            image: Input image (2D for grayscale, 3D for multi-channel)
                   or list of images for multi-arity operators
        
        Returns:
            Filtered image as numpy array
        """
        pass
    
    @abstractmethod
    def validate_children(self) -> bool:
        """Validate that all children produce IMAGE outputs."""
        if len(self.children) != self.arity:
            return False
        return all(child.output_type == NodeOutput.IMAGE for child in self.children)


# ============================================================================
# FEATURE EXTRACTION OPERATORS
# ============================================================================

class FeatureExtractorOperator(FunctionNode):
    """
    Abstract base class for feature extraction operators.
    
    Feature extractors take an image as input and produce a feature vector
    (1D numpy array) as output.
    
    These correspond to the FEATURE_EXTRACTION conceptual layer.
    
    Examples:
        - Histogram extraction
        - HOG (Histogram of Oriented Gradients)
        - LBP (Local Binary Patterns)
        - SIFT (Scale-Invariant Feature Transform)
        - Gabor feature extraction
        - Concatenation of images to vectors
    """
    
    def __init__(
        self,
        name: str,
        arity: int = 1,
        feature_dim: Optional[int] = None,
    ):
        """
        Initialize a feature extraction operator.
        
        Args:
            name: Name of the operator
            arity: Number of inputs (1 for most, >1 for concatenation)
            feature_dim: Expected output feature dimension (None if variable)
        """
        super().__init__(
            node_type=NodeType.FEATURE_EXTRACTION,
            output_type=NodeOutput.FEATURE_VECTOR,
            arity=arity,
            name=name,
        )
        self.feature_dim = feature_dim
    
    @abstractmethod
    def evaluate(
        self,
        input_data: Union[np.ndarray, List[np.ndarray]],
    ) -> np.ndarray:
        """
        Extract features from the input image(s).
        
        Args:
            input_data: Input image(s). Can be:
                       - Single numpy array (image)
                       - List of numpy arrays (for concatenation operators)
        
        Returns:
            Feature vector as 1D numpy array
        """
        pass
    
    @abstractmethod
    def validate_children(self) -> bool:
        """Validate that all children produce IMAGE outputs."""
        if len(self.children) != self.arity:
            return False
        return all(child.output_type == NodeOutput.IMAGE for child in self.children)


# ============================================================================
# CONCATENATION OPERATORS (Feature Concatenation Layer)
# ============================================================================

class ConcatenationOperator(FunctionNode):
    """
    Abstract base class for concatenation operators.
    
    These operators combine multiple feature vectors into a single
    larger feature vector.
    
    Examples:
        - Comb2: Concatenate 2 feature vectors
        - Comb3: Concatenate 3 feature vectors
        - Comb4: Concatenate 4 feature vectors
    """
    
    def __init__(
        self,
        name: str,
        arity: int,
    ):
        """
        Initialize a concatenation operator.
        
        Args:
            name: Name of the operator
            arity: Number of feature vectors to concatenate (2, 3, or 4)
        """
        if arity < 2:
            raise ValueError(f"Concatenation operator must have arity >= 2, got {arity}")
        
        super().__init__(
            node_type=NodeType.CONCATENATION,
            output_type=NodeOutput.FEATURE_VECTOR,
            arity=arity,
            name=name,
        )
    
    @abstractmethod
    def evaluate(self, feature_vectors: List[np.ndarray]) -> np.ndarray:
        """
        Concatenate multiple feature vectors into one.
        
        Args:
            feature_vectors: List of 1D feature vectors
        
        Returns:
            Concatenated feature vector (1D numpy array)
        """
        pass
    
    @abstractmethod
    def validate_children(self) -> bool:
        """
        Validate that all children produce FEATURE_VECTOR outputs.
        """
        if len(self.children) != self.arity:
            return False
        return all(
            child.output_type == NodeOutput.FEATURE_VECTOR
            for child in self.children
        )


# ============================================================================
# CLASSIFICATION & CASCADE OPERATORS
# ============================================================================

class CascadeOperator(FunctionNode):
    """
    Abstract base class for classification and cascade operators.
    
    These operators take a feature vector as input, perform classification,
    and output the predicted class probabilities concatenated with the
    original features.
    
    These correspond to the CLASSIFICATION_CASCADE conceptual layer.
    
    Examples:
        - CCRF: Cascade Random Forest
        - CCERF: Cascade Extremely Randomized Trees
        - CCLR: Cascade Logistic Regression
        - CCSVM: Cascade Support Vector Machine
    """
    
    def __init__(
        self,
        name: str,
        classifier_type: str,
        n_classes: int = 2,
    ):
        """
        Initialize a cascade operator.
        
        Args:
            name: Name of the operator
            classifier_type: Type of classifier ('rf', 'erf', 'lr', 'svm')
            n_classes: Number of output classes
        """
        super().__init__(
            node_type=NodeType.CLASSIFICATION_CASCADE,
            output_type=NodeOutput.FEATURE_VECTOR,
            arity=1,
            name=name,
        )
        self.classifier_type = classifier_type
        self.n_classes = n_classes
        self._classifier = None  # Will be set during training
    
    @abstractmethod
    def evaluate(self, features: np.ndarray) -> np.ndarray:
        """
        Perform cascading classification.
        
        For a feature vector of dimension f_n:
        - Predict class probabilities (C-dimensional vector)
        - Concatenate with original features
        - Output dimension: f_n + C
        
        Args:
            features: Input feature vector (1D numpy array)
        
        Returns:
            Cascaded output: original features + class probabilities
        """
        pass
    
    @abstractmethod
    def train(self, features: np.ndarray, labels: np.ndarray) -> None:
        """
        Train the internal classifier on the given data.
        
        Args:
            features: Training feature vectors (2D numpy array, shape: [n_samples, n_features])
            labels: Training labels (1D numpy array, shape: [n_samples,])
        """
        pass
    
    @abstractmethod
    def validate_children(self) -> bool:
        """Validate that the single child produces FEATURE_VECTOR output."""
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.FEATURE_VECTOR


class ClassificationOperator(FunctionNode):
    """
    Abstract base class for classification operators (non-cascading).
    
    These operators take a feature vector as input and output only
    the predicted class probabilities.
    
    These correspond to the CLASSIFICATION conceptual layer.
    
    Examples:
        - RF: Random Forest
        - ERF: Extremely Randomized Trees
        - LR: Logistic Regression
        - SVM: Support Vector Machine
    """
    
    def __init__(
        self,
        name: str,
        classifier_type: str,
        n_classes: int = 2,
    ):
        """
        Initialize a classification operator.
        
        Args:
            name: Name of the operator
            classifier_type: Type of classifier ('rf', 'erf', 'lr', 'svm')
            n_classes: Number of output classes
        """
        super().__init__(
            node_type=NodeType.CLASSIFICATION,
            output_type=NodeOutput.CLASS_PROBABILITIES,
            arity=1,
            name=name,
        )
        self.classifier_type = classifier_type
        self.n_classes = n_classes
        self._classifier = None  # Will be set during training
    
    @abstractmethod
    def evaluate(self, features: np.ndarray) -> np.ndarray:
        """
        Perform classification and return class probabilities.
        
        Args:
            features: Input feature vector (1D numpy array)
        
        Returns:
            Class probabilities (1D numpy array of shape [n_classes,])
        """
        pass
    
    @abstractmethod
    def train(self, features: np.ndarray, labels: np.ndarray) -> None:
        """
        Train the internal classifier on the given data.
        
        Args:
            features: Training feature vectors (2D numpy array)
            labels: Training labels (1D numpy array)
        """
        pass
    
    @abstractmethod
    def validate_children(self) -> bool:
        """Validate that the single child produces FEATURE_VECTOR output."""
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.FEATURE_VECTOR


# ============================================================================
# SUMMATION OPERATORS (Ensemble Layer)
# ============================================================================

class SummationOperator(FunctionNode):
    """
    Abstract base class for summation operators.
    
    These operators combine class probability vectors from multiple
    classifiers by adding them together.
    
    These correspond to the SUMMATION conceptual layer.
    
    Examples:
        - Sum2: Sum 2 probability vectors
        - Sum3: Sum 3 probability vectors
        - Sum4: Sum 4 probability vectors
    """
    
    def __init__(
        self,
        name: str,
        arity: int,
    ):
        """
        Initialize a summation operator.
        
        Args:
            name: Name of the operator
            arity: Number of probability vectors to sum (2, 3, or 4)
        """
        if arity < 2:
            raise ValueError(f"Summation operator must have arity >= 2, got {arity}")
        
        super().__init__(
            node_type=NodeType.SUMMATION,
            output_type=NodeOutput.CLASS_PROBABILITIES,
            arity=arity,
            name=name,
        )
    
    @abstractmethod
    def evaluate(self, probability_vectors: List[np.ndarray]) -> np.ndarray:
        """
        Sum multiple class probability vectors.
        
        Args:
            probability_vectors: List of 1D probability vectors
        
        Returns:
            Summed probability vector (1D numpy array)
        """
        pass
    
    @abstractmethod
    def validate_children(self) -> bool:
        """
        Validate that all children produce CLASS_PROBABILITIES outputs.
        """
        if len(self.children) != self.arity:
            return False
        return all(
            child.output_type == NodeOutput.CLASS_PROBABILITIES
            for child in self.children
        )
