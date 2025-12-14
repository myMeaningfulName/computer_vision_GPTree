"""
QUICK REFERENCE CARD
====================

This is a condensed reference for the EDLGP interface hierarchy and key methods.
Use this while developing concrete operators.
"""

# =============================================================================
# NODE TYPE ENUM
# =============================================================================
"""
NodeType Enum - The 9 conceptual layers:

1. INPUT                    - Image channels (Gray, Red, Green, Blue)
2. IMAGE_FILTERING          - Filters (Mean, Gau, Sobel, etc.)
3. FEATURE_EXTRACTION       - Extractors (HOG, LBP, SIFT, etc.)
4. CONCATENATION            - Combine features (Comb2, Comb3, Comb4)
5. CLASSIFICATION_CASCADE   - Cascade classifiers (CCRF, CCSVM, etc.)
6. CONCATENATION            - Combine again (optional)
7. CLASSIFICATION           - Classifiers (RF, ERF, LR, SVM)
8. SUMMATION                - Sum probabilities (Sum2, Sum3, Sum4)
9. OUTPUT                   - Majority voting

Fixed layers:  1, 3, 7, 8, 9 (must appear)
Flexible:      2, 4, 5, 6 (optional, 0 or more)
"""

# =============================================================================
# NODE OUTPUT ENUM
# =============================================================================
"""
NodeOutput Enum - Data flowing through the tree:

IMAGE               - 2D or 3D numpy array
FEATURE_VECTOR      - 1D numpy array (features)
CLASS_PROBABILITIES - 1D numpy array (probabilities)
"""

# =============================================================================
# CLASS HIERARCHY
# =============================================================================
"""
GPNode (Abstract base)
  ├── evaluate(input_data) -> Any              [MUST IMPLEMENT]
  ├── validate_children() -> bool              [MUST IMPLEMENT]
  ├── copy() -> GPNode                         [MUST IMPLEMENT]
  ├── get_arity() -> int                       [MUST IMPLEMENT]
  ├── add_child(child) -> bool
  ├── is_terminal() -> bool
  ├── is_complete() -> bool
  ├── set_parameter(key, value) -> None
  └── get_parameter(key, default) -> Any

TerminalNode(GPNode)  [Arity = 0]
  └── Abstract terminal node
      └── Concrete: GrayTerminal, RedTerminal, ParameterTerminal, etc.

FunctionNode(GPNode)  [Arity >= 1]
  ├── FilterOperator(FunctionNode)  [Output: IMAGE]
  │   └── Examples: GaussianFilter, SobelFilter, MaxPooling, etc.
  │
  ├── FeatureExtractorOperator(FunctionNode)  [Output: FEATURE_VECTOR]
  │   └── Examples: HOG, LBP, SIFT, Histogram, etc.
  │
  ├── ConcatenationOperator(FunctionNode)  [Output: FEATURE_VECTOR, Arity: 2-4]
  │   └── Examples: Comb2, Comb3, Comb4
  │
  ├── CascadeOperator(FunctionNode)  [Output: FEATURE_VECTOR, Arity: 1]
  │   ├── train(features, labels) -> None  [MUST IMPLEMENT]
  │   └── Examples: CCRF, CCERF, CCLR, CCSVM
  │
  ├── ClassificationOperator(FunctionNode)  [Output: CLASS_PROBABILITIES, Arity: 1]
  │   ├── train(features, labels) -> None  [MUST IMPLEMENT]
  │   └── Examples: RF, ERF, LR, SVM
  │
  └── SummationOperator(FunctionNode)  [Output: CLASS_PROBABILITIES, Arity: 2-4]
      └── Examples: Sum2, Sum3, Sum4

GPTree
  ├── evaluate(image) -> ndarray
  ├── predict(image) -> int
  ├── validate() -> (bool, List[str])
  ├── copy() -> GPTree
  ├── get_subtree(node_id) -> GPNode
  ├── replace_subtree(parent_id, child_idx, new_root) -> bool
  ├── get_nodes_by_type(node_type) -> List[GPNode]
  ├── depth -> int
  ├── size -> int
  └── fitness -> float

TreeValidator (static methods)
  ├── check_conceptual_layers(tree) -> (bool, List[str])
  ├── check_depth_limit(tree, max_depth) -> bool
  └── check_size_limit(tree, max_size) -> bool
"""

# =============================================================================
# IMPLEMENTING A NEW FILTER OPERATOR
# =============================================================================
"""
Template for new filter:

from edlgp.interfaces import FilterOperator, NodeOutput
import numpy as np

class MyNewFilter(FilterOperator):
    def __init__(self, param1=default_value):
        super().__init__(
            name="MyName",
            arity=1,  # or 2 for binary operations
            supports_channels=['gray']
        )
        self.set_parameter('param1', param1)
    
    def evaluate(self, input_data: np.ndarray) -> np.ndarray:
        # input_data is usually dummy, get actual input from children
        if len(self.children) != 1:
            raise ValueError("Expected 1 child")
        
        image = self.children[0].evaluate(input_data)  # Get from child
        param = self.get_parameter('param1')
        
        # Apply your filter
        result = your_filter_function(image, param)
        
        return result.astype(np.float32)
    
    def validate_children(self) -> bool:
        if len(self.children) != self.arity:
            return False
        # Check all children output IMAGE
        return all(c.output_type == NodeOutput.IMAGE for c in self.children)
    
    def copy(self):
        param = self.get_parameter('param1')
        new = MyNewFilter(param)
        new.parameters = self.parameters.copy()
        return new
"""

# =============================================================================
# IMPLEMENTING A NEW FEATURE EXTRACTOR
# =============================================================================
"""
Template for new feature extractor:

from edlgp.interfaces import FeatureExtractorOperator, NodeOutput
import numpy as np

class MyNewExtractor(FeatureExtractorOperator):
    def __init__(self):
        super().__init__(
            name="MyExtractor",
            arity=1,  # or more for concatenation
            feature_dim=None  # or specific dimension if known
        )
    
    def evaluate(self, input_data: np.ndarray) -> np.ndarray:
        if len(self.children) != 1:
            raise ValueError("Expected 1 child")
        
        image = self.children[0].evaluate(input_data)
        
        # Extract features
        features = extract_my_features(image)
        
        # Ensure 1D output
        if len(features.shape) > 1:
            features = features.flatten()
        
        return features.astype(np.float32)
    
    def validate_children(self) -> bool:
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.IMAGE
    
    def copy(self):
        return MyNewExtractor()
"""

# =============================================================================
# IMPLEMENTING A CLASSIFIER
# =============================================================================
"""
Template for new classifier:

from edlgp.interfaces import ClassificationOperator, NodeOutput
import numpy as np

class MyNewClassifier(ClassificationOperator):
    def __init__(self, param1=default):
        super().__init__(
            name="MyClassifier",
            classifier_type="my_type",
            n_classes=2  # Update in train()
        )
        self.set_parameter('param1', param1)
        self._classifier = None
    
    def evaluate(self, features: np.ndarray) -> np.ndarray:
        if self._classifier is None:
            raise ValueError("Must train before evaluation")
        
        if len(self.children) != 1:
            raise ValueError("Expected 1 child")
        
        child_features = self.children[0].evaluate(features)
        
        # Make prediction
        probs = self._classifier.predict_proba(child_features.reshape(1, -1))[0]
        
        return probs.astype(np.float32)
    
    def train(self, features: np.ndarray, labels: np.ndarray) -> None:
        # features: shape (n_samples, n_features)
        # labels: shape (n_samples,)
        
        from my_library import MyClassifierImpl
        
        param = self.get_parameter('param1')
        self._classifier = MyClassifierImpl(param)
        self._classifier.fit(features, labels)
        self.n_classes = len(np.unique(labels))
    
    def validate_children(self) -> bool:
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.FEATURE_VECTOR
    
    def copy(self):
        param = self.get_parameter('param1')
        new = MyNewClassifier(param)
        new.parameters = self.parameters.copy()
        # Don't copy _classifier - it needs retraining
        return new
"""

# =============================================================================
# COMMON MISTAKES TO AVOID
# =============================================================================
"""
❌ DON'T:
  - Forget to call super().__init__()
  - Return wrong output type from evaluate()
  - Skip validate_children() implementation
  - Copy trained classifiers in copy()
  - Use self.children directly without checking length
  - Ignore parameter ranges during implementation
  - Forget to flatten feature outputs
  - Not check arity matches in evaluate()

✓ DO:
  - Always validate arity in evaluate()
  - Check output types in validate_children()
  - Use get_parameter/set_parameter for tuning
  - Implement all abstract methods
  - Return correct numpy dtypes (float32)
  - Add docstrings and type hints
  - Normalize/scale outputs appropriately
  - Handle edge cases gracefully
"""

# =============================================================================
# DATA FLOW THROUGH OPERATORS
# =============================================================================
"""
Input Image
    ↓
TerminalNode (Gray channel)
    ↓ evaluate returns: IMAGE (2D ndarray)
FilterOperator (e.g., GaussianFilter)
    ↓ evaluate returns: IMAGE (2D ndarray)
FeatureExtractorOperator (e.g., HOG)
    ↓ evaluate returns: FEATURE_VECTOR (1D ndarray)
ConcatenationOperator (optional)
    ↓ evaluate returns: FEATURE_VECTOR (1D ndarray)
CascadeOperator (optional)
    ↓ evaluate returns: FEATURE_VECTOR (1D ndarray, extended)
ConcatenationOperator (optional)
    ↓ evaluate returns: FEATURE_VECTOR (1D ndarray)
ClassificationOperator (required)
    ↓ evaluate returns: CLASS_PROBABILITIES (1D ndarray, C elements)
SummationOperator (multiple classifiers)
    ↓ evaluate returns: CLASS_PROBABILITIES (1D ndarray)
Output
    ↓
argmax(CLASS_PROBABILITIES) → Class label
"""

# =============================================================================
# PARAMETER MANAGEMENT PATTERN
# =============================================================================
"""
In __init__:
    self.set_parameter('sigma', 1.5)
    self.set_parameter('n_trees', 100)

In evaluate():
    sigma = self.get_parameter('sigma', 1.0)  # default=1.0 if not set
    n_trees = self.get_parameter('n_trees', 100)

In copy():
    new_node = MyNode()
    new_node.parameters = self.parameters.copy()
    return new_node

Note: Parameters are automatically evolved by genetic operators!
"""

# =============================================================================
# QUICK TYPE CHECKING
# =============================================================================
"""
Node output type constraints:

FilterOperator children:
    ✓ All must output: IMAGE

FeatureExtractorOperator children:
    ✓ All must output: IMAGE

ConcatenationOperator children:
    ✓ All must output: FEATURE_VECTOR

CascadeOperator children:
    ✓ Must output: FEATURE_VECTOR
    ✓ Exactly 1 child

ClassificationOperator children:
    ✓ Must output: FEATURE_VECTOR
    ✓ Exactly 1 child

SummationOperator children:
    ✓ All must output: CLASS_PROBABILITIES
    ✓ 2-4 children

validate_children() should always check:
    1. len(self.children) == self.arity
    2. Each child.output_type matches expected input
"""

# =============================================================================
# EVALUATION EXAMPLE
# =============================================================================
"""
Given tree structure:
    
    RF (ClassificationOperator)
    └─ HOG (FeatureExtractorOperator)
       └─ Gau (FilterOperator)
          └─ Gray (TerminalNode)

Evaluation of image:
    1. tree.evaluate(image)
    2. RF.evaluate(image)
    3. RF calls child (HOG).evaluate(image)
    4. HOG.evaluate(image)
    5. HOG calls child (Gau).evaluate(image)
    6. Gau.evaluate(image)
    7. Gau calls child (Gray).evaluate(image)
    8. Gray.evaluate(image) → returns grayscale image
    9. Gau applies gaussian → returns filtered image
    10. HOG extracts features → returns feature vector
    11. RF classifies → returns class probabilities
    12. tree.predict(image) → argmax(probabilities)
"""

# =============================================================================
# KEY METHODS SUMMARY
# =============================================================================
"""
MUST IMPLEMENT (Abstract):
    evaluate(input_data) -> Any
    validate_children() -> bool
    copy() -> GPNode
    get_arity() -> int

SHOULD IMPLEMENT (Trainable nodes):
    train(features: ndarray, labels: ndarray) -> None

USEFUL HELPER METHODS:
    add_child(child) -> bool
    is_terminal() -> bool
    is_complete() -> bool
    set_parameter(key, value) -> None
    get_parameter(key, default) -> Any
"""

# =============================================================================
# TESTING YOUR IMPLEMENTATION
# =============================================================================
"""
Test checklist:

1. Test node creation:
    node = MyNode()
    assert node.arity == expected_arity

2. Test validate_children():
    node.add_child(child1)
    node.add_child(child2)
    assert node.validate_children()

3. Test evaluate():
    node.add_child(child)
    output = node.evaluate(input_data)
    assert output.shape == expected_shape

4. Test copy():
    node2 = node.copy()
    assert node2 is not node
    assert node2.parameters == node.parameters

5. Test arity checking:
    try:
        node.add_child(child)  # When already full
        assert False
    except ValueError:
        pass  # Expected

6. Test output types:
    assert node.output_type == NodeOutput.IMAGE
    # or FEATURE_VECTOR or CLASS_PROBABILITIES
"""
