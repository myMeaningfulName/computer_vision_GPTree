"""
EDLGP Interfaces - Architecture Overview

This module contains all abstract base classes and interfaces for the EDLGP framework.

File Structure:
- node.py: Core node types (GPNode, TerminalNode, FunctionNode)
- operators.py: Operator interfaces for each conceptual layer
- tree.py: Tree structure and validation
- README.md: Detailed documentation
"""

# =============================================================================
# CONCEPTUAL LAYER ARCHITECTURE
# =============================================================================

"""
The EDLGP tree follows a 9-layer conceptual architecture:

┌─────────────────────────────────────────────────────────────────────┐
│                         GP TREE STRUCTURE                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Layer 9: OUTPUT (Fixed)                                            │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Majority voting on class probabilities                       │   │
│  │ Output: Final class label                                   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 8: SUMMATION (Fixed)      │                                  │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Sum2, Sum3, Sum4: Combine probability vectors               │   │
│  │ Input: List of class probability vectors                    │   │
│  │ Output: Summed class probability vector                     │   │
│  │ Arity: 2, 3, or 4 (multiple classifiers)                    │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 7: CLASSIFICATION (Fixed) │                                  │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ RF, ERF, LR, SVM                                             │   │
│  │ Input: Feature vectors                                      │   │
│  │ Output: Class probability vectors                           │   │
│  │ Arity: 1 (requires training)                                │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 6: CONCATENATION (Flexible)                                  │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Comb2, Comb3, Comb4 (Optional, 0 or more)                   │   │
│  │ Input: Multiple feature vectors                             │   │
│  │ Output: Concatenated feature vector                         │   │
│  │ Arity: 2, 3, or 4                                           │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 5: CLASSIFICATION_CASCADE (Flexible)                         │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ CCRF, CCERF, CCLR, CCSVM (Optional, 0 or more)              │   │
│  │ Input: Feature vectors                                      │   │
│  │ Output: Features + class probabilities                      │   │
│  │ Arity: 1 (cascade adds C dimensions to output)              │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 4: CONCATENATION (Flexible)                                  │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Comb2, Comb3, Comb4 (Optional, 0 or more)                   │   │
│  │ Input: Multiple feature vectors                             │   │
│  │ Output: Concatenated feature vector                         │   │
│  │ Arity: 2, 3, or 4                                           │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 3: FEATURE_EXTRACTION (Fixed)                                │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Hist, HOG, LBP, SIFT, GaborFE, SobelFE, etc.                │   │
│  │ Input: Image(s)                                             │   │
│  │ Output: Feature vector(s)                                   │   │
│  │ Arity: 1 (or more for concatenation extractors)             │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 2: IMAGE_FILTERING (Flexible)                                │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Mean, Median, Gau, GauD, LoG, Sobel, Gabor, etc.            │   │
│  │ Input: Image                                                │   │
│  │ Output: Filtered image                                      │   │
│  │ Arity: 1 (or 2 for pooling arithmetic)                      │   │
│  │ Optional: 0 or more layers                                  │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                  ▲                                   │
│  Layer 1: INPUT (Fixed)          │                                  │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │ Terminals: Red, Green, Blue, Gray (image channels)          │   │
│  │ Terminals: t, d, f, θ, o₁, o₂, σ (parameters)              │   │
│  │ Output: Image channels or parameter values                  │   │
│  │ Arity: 0 (terminal nodes)                                   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│                                                                      │
├─────────────────────────────────────────────────────────────────────┤
│ FIXED LAYERS: Must appear in every tree                             │
│ - INPUT (layer 1)                                                   │
│ - FEATURE_EXTRACTION (layer 3)                                      │
│ - CLASSIFICATION (layer 7)                                          │
│ - SUMMATION (layer 8)                                               │
│ - OUTPUT (layer 9)                                                  │
│                                                                      │
│ FLEXIBLE LAYERS: Optional, can appear 0 or more times               │
│ - IMAGE_FILTERING (layer 2)                                         │
│ - CONCATENATION (layers 4 and 6)                                    │
│ - CLASSIFICATION_CASCADE (layer 5)                                  │
└─────────────────────────────────────────────────────────────────────┘


CLASS HIERARCHY:
================

GPNode (Abstract)
├── TerminalNode (Abstract, arity=0)
│   └── [Concrete: Gray, Red, Green, Blue, t, d, f, θ, etc.]
│
└── FunctionNode (Abstract, arity>=1)
    ├── FilterOperator (IMAGE_FILTERING layer)
    │   ├── Mean, Median, Min, Max
    │   ├── Gau, GauD, Lap, LoG1, LoG2
    │   ├── Sobel, Gabor, LBPF, HOGF
    │   ├── Sqrt, ReLU, AddMaxP, SubMaxP
    │   └── (arity: 1 or 2)
    │
    ├── FeatureExtractorOperator (FEATURE_EXTRACTION layer)
    │   ├── Hist, HOG, LBP, SIFT
    │   ├── LBPFE, HOGFE, SobelFE, GaborFE, GauFE, GauDFE
    │   ├── Conca (concatenation inside feature extraction)
    │   └── (arity: 1 or more)
    │
    ├── ConcatenationOperator (CONCATENATION layers 4, 6)
    │   ├── Comb2, Comb3, Comb4
    │   └── (arity: 2, 3, or 4)
    │
    ├── CascadeOperator (CLASSIFICATION_CASCADE layer 5)
    │   ├── CCRF, CCERF, CCLR, CCSVM
    │   └── (arity: 1)
    │
    ├── ClassificationOperator (CLASSIFICATION layer 7)
    │   ├── RF, ERF, LR, SVM
    │   └── (arity: 1)
    │
    └── SummationOperator (SUMMATION layer 8)
        ├── Sum2, Sum3, Sum4
        └── (arity: 2, 3, or 4)


DATA FLOW:
==========

Input Image
    │
    ├─ Gray channel (TerminalNode)
    ├─ Red channel (TerminalNode)
    ├─ Green channel (TerminalNode)
    └─ Blue channel (TerminalNode)
            │
            ▼
    IMAGE_FILTERING Layer (Flexible)
    Mean, Median, Gau, Sobel, etc.
    Output: IMAGE (numpy array)
            │
            ▼
    FEATURE_EXTRACTION Layer (Fixed)
    HOG, LBP, SIFT, Hist, etc.
    Output: FEATURE_VECTOR (1D numpy array)
            │
            ├─────────────────────┐
            │                     │
            ▼                     │
    CONCATENATION (Optional)      │
    Comb2, Comb3, Comb4           │
    Output: FEATURE_VECTOR        │
            │                     │
            ├─────────────────────┤
            │                     │
            ▼                     │
    CLASSIFICATION_CASCADE (Optional)
    CCRF, CCERF, CCLR, CCSVM      │
    Output: FEATURE_VECTOR + PROBS│
            │                     │
            ├─────────────────────┤
            │                     │
            ▼                     │
    CONCATENATION (Optional)      │
    Comb2, Comb3, Comb4           │
    Output: FEATURE_VECTOR        │
            │                     │
            └─────────────────────┘
                     │
                     ▼
    CLASSIFICATION Layer (Fixed)
    RF, ERF, LR, SVM
    Output: CLASS_PROBABILITIES (1D numpy array)
            │
            (Multiple classifiers)
            │
            ▼
    SUMMATION Layer (Fixed)
    Sum2, Sum3, Sum4
    Output: CLASS_PROBABILITIES
            │
            ▼
    OUTPUT Layer (Fixed)
    Majority Voting
    Output: CLASS_LABEL (integer)


KEY INTERFACES:
===============

1. GPNode
   - evaluate(input_data) -> Any
   - get_arity() -> int
   - validate_children() -> bool
   - add_child(child) -> bool
   - is_terminal() -> bool
   - is_complete() -> bool
   - copy() -> GPNode

2. FilterOperator (extends FunctionNode)
   - evaluate(image: ndarray) -> ndarray
   - validate_children() -> bool

3. FeatureExtractorOperator (extends FunctionNode)
   - evaluate(input_data) -> ndarray
   - validate_children() -> bool

4. ConcatenationOperator (extends FunctionNode)
   - evaluate(feature_vectors: List[ndarray]) -> ndarray
   - validate_children() -> bool

5. CascadeOperator (extends FunctionNode)
   - evaluate(features: ndarray) -> ndarray
   - train(features: ndarray, labels: ndarray) -> None
   - validate_children() -> bool

6. ClassificationOperator (extends FunctionNode)
   - evaluate(features: ndarray) -> ndarray
   - train(features: ndarray, labels: ndarray) -> None
   - validate_children() -> bool

7. SummationOperator (extends FunctionNode)
   - evaluate(probability_vectors: List[ndarray]) -> ndarray
   - validate_children() -> bool

8. GPTree
   - evaluate(image: ndarray) -> ndarray
   - predict(image: ndarray) -> int
   - validate() -> Tuple[bool, List[str]]
   - copy() -> GPTree
   - get_subtree(node_id: str) -> GPNode
   - replace_subtree(...) -> bool


DESIGN PATTERNS:
================

1. Strategy Pattern: Each operator type encapsulates a different strategy
2. Composite Pattern: Tree structure with component nodes
3. Type System: Strongly-typed GP using enums (NodeType, NodeOutput)
4. Visitor-like: Tree traversal in validate(), copy(), etc.
5. Factory Pattern: For creating nodes (will be in concrete implementations)
6. Decorator Pattern: Cascade operators decorate features
"""

__all__ = [
    # From node.py
    "GPNode",
    "TerminalNode", 
    "FunctionNode",
    "NodeType",
    "NodeOutput",
    
    # From operators.py
    "FilterOperator",
    "FeatureExtractorOperator",
    "ConcatenationOperator",
    "CascadeOperator",
    "ClassificationOperator",
    "SummationOperator",
    
    # From tree.py
    "GPTree",
    "TreeValidator",
]
