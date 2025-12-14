# EDLGP Interfaces and Object-Oriented Architecture

## Overview

This document describes the object-oriented design of the EDLGP framework. The architecture is built around a flexible node-tree structure that maps to the 9 conceptual layers described in the paper.

## Directory Structure

```
edlgp/interfaces/
├── __init__.py              # Module exports
├── node.py                  # Core node and base classes
├── operators.py             # Operator interfaces for each layer
└── tree.py                  # Tree structure and validation
```

## Core Components

### 1. Node Interface (`node.py`)

#### `NodeType` Enum
Defines all 9 conceptual layers in the GP tree:
- `INPUT` - Image channels and parameters
- `IMAGE_FILTERING` - Image filtering operations
- `FEATURE_EXTRACTION` - Feature extraction operations
- `CONCATENATION` - Feature vector concatenation
- `CLASSIFICATION_CASCADE` - Cascading classifiers
- `CLASSIFICATION` - Final classifiers
- `SUMMATION` - Ensemble probability summation
- `OUTPUT` - Final prediction via majority voting

#### `NodeOutput` Enum
Defines output types:
- `IMAGE` - 2D or 3D numpy array
- `FEATURE_VECTOR` - 1D numpy array of features
- `CLASS_PROBABILITIES` - 1D numpy array of class probabilities

#### `GPNode` Abstract Base Class
**Purpose**: Base class for all nodes in the GP tree.

**Key Attributes**:
- `node_id`: Unique identifier
- `node_type`: Which conceptual layer this node belongs to
- `output_type`: Type of output this node produces
- `arity`: Expected number of children
- `children`: List of child nodes
- `parent`: Reference to parent node
- `parameters`: Dynamic parameters specific to the node

**Key Methods**:
- `evaluate(input_data)`: Process input and return output
- `get_arity()`: Return expected number of children
- `validate_children()`: Check children are correct and valid
- `add_child(child)`: Add a child node
- `remove_child(index)`: Remove a child
- `is_terminal()`: Check if leaf node
- `is_complete()`: Check if all children are present
- `copy()`: Deep copy the node
- `set_parameter(key, value)`: Set node parameter
- `get_parameter(key, default)`: Get node parameter

#### `TerminalNode` Abstract Base Class
**Purpose**: Base class for leaf nodes (arity = 0).

**Characteristics**:
- Cannot have children
- Represents inputs (image channels, parameters)
- `validate_children()` returns True only if no children

#### `FunctionNode` Abstract Base Class
**Purpose**: Base class for non-leaf nodes (arity >= 1).

**Characteristics**:
- Must have at least 1 child
- Performs operations on children's outputs
- `validate_children()` checks correct number and types of children

---

### 2. Operator Interfaces (`operators.py`)

Each operator type corresponds to one conceptual layer and inherits from appropriate base class.

#### `FilterOperator` (IMAGE_FILTERING Layer)
**Purpose**: Image filtering operations that transform images.

**Output Type**: `IMAGE`
**Arity**: Typically 1 (some like AddMaxP have arity 2)
**Input**: Image(s) - 2D or 3D numpy array

**Examples**:
- Mean, Median, Min, Max filters
- Gaussian, Laplacian, LoG filters
- Sobel, Gabor filters
- LBP_F, HOG_F (filter versions)
- Max pooling, pooling arithmetic (AddMaxP, SubMaxP)

**Responsibilities**:
- Implement `evaluate(image)` - apply filter
- Implement `validate_children()` - ensure children output IMAGE
- Handle parameter ranges (sigma, orientation, frequency)

#### `FeatureExtractorOperator` (FEATURE_EXTRACTION Layer)
**Purpose**: Extract feature vectors from images.

**Output Type**: `FEATURE_VECTOR`
**Arity**: Typically 1 (Conca has arity 2+)
**Input**: Image(s) - 2D or 3D numpy array
**Output**: 1D feature vector

**Examples**:
- Histogram (Hist) - extract histogram features
- HOG - Histogram of Oriented Gradients
- LBP - Local Binary Patterns
- SIFT - Scale-Invariant Features
- GaborFE, SobelFE, GauFE, GauDFE - filter-based extraction
- Conca - concatenate multiple images

**Responsibilities**:
- Implement `evaluate(input_data)` - extract features
- Implement `validate_children()` - ensure children output IMAGE
- Optional: Track feature dimension

#### `ConcatenationOperator` (CONCATENATION Layer)
**Purpose**: Combine multiple feature vectors into one.

**Output Type**: `FEATURE_VECTOR`
**Arity**: 2, 3, or 4
**Input**: List of feature vectors
**Output**: Concatenated feature vector

**Examples**:
- Comb2 - concatenate 2 vectors
- Comb3 - concatenate 3 vectors
- Comb4 - concatenate 4 vectors

**Responsibilities**:
- Implement `evaluate(feature_vectors)` - concatenate features
- Implement `validate_children()` - ensure all children output FEATURE_VECTOR

#### `CascadeOperator` (CLASSIFICATION_CASCADE Layer)
**Purpose**: Classify and cascade - add class probabilities to features.

**Output Type**: `FEATURE_VECTOR`
**Arity**: 1
**Input**: Feature vector
**Output**: Original features + class probabilities (f_n + C dimensions)

**Examples**:
- CCRF - Cascade Random Forest
- CCERF - Cascade Extremely Randomized Trees
- CCLR - Cascade Logistic Regression
- CCSVM - Cascade Support Vector Machine

**Characteristics**:
- Must be trained before evaluation
- Adds C new dimensions (class probabilities) to feature vector

**Responsibilities**:
- Implement `evaluate(features)` - classify and cascade
- Implement `train(features, labels)` - train internal classifier
- Implement `validate_children()` - ensure child outputs FEATURE_VECTOR

#### `ClassificationOperator` (CLASSIFICATION Layer)
**Purpose**: Classify and return class probabilities.

**Output Type**: `CLASS_PROBABILITIES`
**Arity**: 1
**Input**: Feature vector
**Output**: Class probability vector (C-dimensional)

**Examples**:
- RF - Random Forest
- ERF - Extremely Randomized Trees
- LR - Logistic Regression
- SVM - Support Vector Machine

**Characteristics**:
- Must be trained before evaluation
- Direct classification without cascading

**Responsibilities**:
- Implement `evaluate(features)` - classify and return probabilities
- Implement `train(features, labels)` - train internal classifier
- Implement `validate_children()` - ensure child outputs FEATURE_VECTOR

#### `SummationOperator` (SUMMATION Layer)
**Purpose**: Ensemble combination by summing probabilities.

**Output Type**: `CLASS_PROBABILITIES`
**Arity**: 2, 3, or 4
**Input**: List of probability vectors
**Output**: Summed probability vector

**Examples**:
- Sum2 - sum 2 probability vectors
- Sum3 - sum 3 probability vectors
- Sum4 - sum 4 probability vectors

**Responsibilities**:
- Implement `evaluate(probability_vectors)` - sum probabilities
- Implement `validate_children()` - ensure all children output CLASS_PROBABILITIES

---

### 3. Tree Structure (`tree.py`)

#### `GPTree` Class
**Purpose**: Main structure representing a complete model for image classification.

**Attributes**:
- `root`: Root node of the tree
- `fitness`: Fitness value (e.g., accuracy)
- `training_accuracy`: Accuracy on training set
- `test_accuracy`: Accuracy on test set
- `depth`: Maximum depth (property)
- `size`: Total number of nodes (property)

**Key Methods**:
- `evaluate(image)` - Process image through tree
- `predict(image)` - Predict class label
- `validate()` - Check tree structure validity
- `copy()` - Create deep copy
- `get_subtree(node_id)` - Retrieve subtree
- `get_nodes_by_type(node_type)` - Find nodes by type
- `replace_subtree(parent_id, child_index, new_root)` - Replace subtree

**Conceptual Layer Structure**:

Fixed layers (must appear):
1. INPUT - Provides image channels and parameters
2. FEATURE_EXTRACTION - Extracts initial features
3. CLASSIFICATION - Performs classification
4. SUMMATION - Combines multiple classifiers
5. OUTPUT - Majority voting on probabilities

Flexible layers (optional, can appear multiple times):
- IMAGE_FILTERING - Between INPUT and FEATURE_EXTRACTION
- CONCATENATION - Between FEATURE_EXTRACTION and CLASSIFICATION_CASCADE
- CLASSIFICATION_CASCADE - Between CONCATENATION layers

#### `TreeValidator` Class
**Purpose**: Static utility methods for tree validation.

**Methods**:
- `check_conceptual_layers(tree)` - Verify required layers present
- `check_depth_limit(tree, max_depth)` - Check depth constraint
- `check_size_limit(tree, max_size)` - Check size constraint

---

## Design Patterns

### 1. Strongly Typed GP
- Output types are enforced through NodeOutput enum
- Each operator validates children's output types
- Prevents invalid tree structures

### 2. Flexible Arity
- Operators specify expected arity (1, 2, 3, or 4)
- TerminalNode: arity = 0
- FunctionNode: arity >= 1
- Concatenation: arity >= 2

### 3. Parameter Handling
- Dynamic parameter dictionary in each node
- Support for tunable parameters (RF n_trees, Gabor frequency, etc.)
- Parameters are automatically evolved by genetic operators

### 4. Lazy Evaluation
- Tree structure is created first
- Evaluation occurs only when needed
- Nodes can be re-evaluated on different inputs

### 5. Tree Manipulation
- Copy: Create deep copies for reproduction
- Crossover: Replace subtrees (via replace_subtree)
- Mutation: Modify subtrees
- Validation: Check structural constraints

---

## Usage Examples

### Creating a Simple Tree Manually

```python
from edlgp.interfaces import GPNode, NodeType, NodeOutput
from edlgp.interfaces import FilterOperator, FeatureExtractorOperator
from edlgp.interfaces import ClassificationOperator
from edlgp.interfaces import GPTree

# This would be implemented by concrete classes in actual usage
# Here just showing the interface pattern

# Create nodes (concrete implementations would derive from these)
input_node = InputTerminal('gray')  # Grayscale input
filter_node = GaussianFilter()  # Apply Gaussian filter
extractor_node = HOGExtractor()  # Extract HOG features
classifier_node = RandomForestClassifier()  # Classify

# Build tree structure
filter_node.add_child(input_node)
extractor_node.add_child(filter_node)
classifier_node.add_child(extractor_node)

# Create tree
tree = GPTree(classifier_node)

# Validate and use
is_valid, errors = tree.validate()
if is_valid:
    prediction = tree.predict(image)
```

### Validating Tree Constraints

```python
from edlgp.interfaces import TreeValidator

# Check depth
if TreeValidator.check_depth_limit(tree, max_depth=10):
    print("Tree depth is valid")

# Check size
if TreeValidator.check_size_limit(tree, max_size=100):
    print("Tree size is valid")
```

### Tree Manipulation

```python
# Get all nodes of a type
filter_nodes = tree.get_nodes_by_type(NodeType.IMAGE_FILTERING)

# Copy tree for reproduction
tree_copy = tree.copy()

# Replace subtree for mutation
new_subtree = create_random_subtree()
tree.replace_subtree(parent_id, child_index, new_subtree)
```

---

## Implementation Roadmap

When implementing concrete operators, follow this pattern:

```python
from edlgp.interfaces import FilterOperator, NodeType, NodeOutput
import cv2
import numpy as np

class GaussianFilter(FilterOperator):
    """Concrete implementation of Gaussian filter."""
    
    def __init__(self):
        super().__init__(
            name="Gau",
            arity=1,
            supports_channels=['gray', 'red', 'green', 'blue']
        )
    
    def evaluate(self, image: np.ndarray) -> np.ndarray:
        # Get sigma parameter (auto-evolved)
        sigma = self.get_parameter('sigma', 1.0)
        
        # Evaluate child to get input image
        child_image = self.children[0].evaluate(input_data)
        
        # Apply Gaussian filter
        return cv2.GaussianBlur(child_image, (5, 5), sigma)
    
    def validate_children(self) -> bool:
        if len(self.children) != 1:
            return False
        return self.children[0].output_type == NodeOutput.IMAGE
    
    def copy(self):
        new_node = GaussianFilter()
        new_node.parameters = self.parameters.copy()
        return new_node
```

---

## Key Design Decisions

1. **Abstract vs Concrete**: All operators are abstract, concrete implementations inherit
2. **Type Safety**: NodeOutput enum ensures correct data flows
3. **Parameter Evolution**: Dynamic parameter dict allows automatic tuning
4. **Validation**: Every node type has specific validation logic
5. **Flexibility**: Optional layers allow shallow and deep models
6. **Separation of Concerns**: Each layer has single responsibility

---

## Summary

This OOP architecture provides:
- ✓ Clear separation between interface and implementation
- ✓ Type-safe tree structures
- ✓ Flexible operator composition
- ✓ Easy extension with new operators
- ✓ Robust validation and error checking
- ✓ Efficient tree manipulation for genetic operators
