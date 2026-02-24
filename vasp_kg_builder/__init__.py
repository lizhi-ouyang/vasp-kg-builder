"""
VASP Knowledge Graph Builder
===========================
A Python library to generate VASP input files from CIF crystal structures
using knowledge graph ontology from Neo4j.

Author: Matrix Agent
"""

__version__ = "1.0.0"
__author__ = "Matrix Agent"

# Core classes
from .generator import VaspInputGenerator, generate_vasp_inputs, VaspGeneratorConfig

# Enums
from .enums import (
    CalculationType, 
    FunctionalType, 
    SpinMode,
    SmearingType,
    IBRIONMode,
    PrecisionLevel
)

# Structure
from .structure import CrystalStructure, CIFParser

# Writers
from .writers import (
    IncarParameters,
    IncarWriter,
    PoscarWriter,
    KpointsParameters,
    KpointsWriter,
    PotcarWriter,
    VaspInputSet
)

# Graph interface
from .graph import Neo4jInterface, KnowledgeGraphFallback

__all__ = [
    # Core
    "VaspInputGenerator",
    "generate_vasp_inputs", 
    "VaspGeneratorConfig",
    
    # Enums
    "CalculationType",
    "FunctionalType", 
    "SpinMode",
    "SmearingType",
    "IBRIONMode",
    "PrecisionLevel",
    
    # Structure
    "CrystalStructure",
    "CIFParser",
    
    # Writers
    "IncarParameters",
    "IncarWriter",
    "PoscarWriter", 
    "KpointsParameters",
    "KpointsWriter",
    "PotcarWriter",
    "VaspInputSet",
    
    # Graph
    "Neo4jInterface",
    "KnowledgeGraphFallback",
]
