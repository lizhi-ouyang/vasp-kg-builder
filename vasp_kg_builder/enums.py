"""
Enumeration types for VASP calculations
=====================================
Defines calculation types, functional types, and other enumerated values
used throughout the VASP input generation library.

Author: Matrix Agent
"""

from enum import Enum
from typing import Optional


class CalculationType(Enum):
    """
    Supported VASP calculation types.
    These map to the Calculation_Types in the knowledge graph.
    """
    # Basic calculations
    STATIC = "static"                    # Single point energy calculation
    RELAXATION = "relaxation"           # Ionic position optimization
    CELL_RELAXATION = "cell_relaxation" # Volume and shape optimization
    MOLECULAR_DYNAMICS = "md"           # Ab-initio molecular dynamics
    
    # Electronic properties
    DOS = "dos"                          # Density of States
    BAND_STRUCTURE = "band_structure"   # Electronic band structure
    OPTICAL = "optical"                  # Optical properties
    
    # Advanced calculations
    PHONON = "phonon"                   # Phonon frequencies
    ELASTIC = "elastic"                 # Elastic constants
    DIELECTRIC = "dielectric"            # Dielectric properties
    GW = "gw"                           # GW quasiparticle calculations
    HYBRID = "hybrid"                   # Hybrid functional calculation
    METAGGA = "metagga"                 # Meta-GGA calculation
    
    # Special
    NEB = "neb"                         # Nudged Elastic Band
    DIMER = "dimer"                     # Dimer method for transition states


class FunctionalType(Enum):
    """
    Exchange-correlation functionals supported by VASP.
    These map to the Methods in the knowledge graph.
    """
    # LDA
    LDA = "lda"                         # Local Density Approximation
    CA = "ca"                          # Ceperley-Alder (default LDA)
    
    # GGA (Generalized Gradient Approximation)
    PBE = "pbe"                        # Perdew-Burke-Ernzerhof
    PW91 = "pw91"                      # Perdew-Wang 1991
    RPBE = "rpbe"                      # Revised PBE
    PBESOL = "pbesol"                  # PBE for solids
    AM05 = "am05"                      # AM05 functional
    
    # Meta-GGA
    TPSS = "tpss"                      # Tao-Perdew-Staroverov-Scuseria
    RTPSS = "rtpss"                    # Revised TPSS
    M06L = "m06l"                      # M06-Local
    MBJ = "mbj"                        # Modified Becke-Johnson
    
    # Hybrid functionals
    PBE0 = "pbe0"                      # PBE0 (25% exact exchange)
    HSE06 = "hse06"                    # Heyd-Scuseria-Ernzerhof
    B3LYP = "b3lyp"                   # B3LYP hybrid functional
    HF = "hf"                          # Pure Hartree-Fock
    
    # van der Waals
    DFTD2 = "dftd2"                   # DFT-D2 correction
    DFTD3 = "dftd3"                   # DFT-D3 correction
    TS = "ts"                         # Tkatchenko-Scheffler
    VDWDF = "vdwdf"                   # van der Waals-DF


class SpinMode(Enum):
    """
    Spin polarization settings.
    """
    NON_SPIN_POLARIZED = "none"        # No spin polarization (ISPIN=1)
    COLLINEAR = "collinear"            # Collinear spin polarization (ISPIN=2)
    NON_COLLINEAR = "non_collinear"    # Non-collinear with spin-orbit


class SmearingType(Enum):
    """
    Smearing methods for electronic occupation.
    """
    FERMI = "fermi"                    # Fermi-Dirac smearing (ISMEAR=-1)
    GAUSSIAN = "gaussian"              # Gaussian smearing (ISMEAR=0)
    TETRAHEDRON = "tetra"              # Tetrahedron method (ISMEAR=-4)
    BLOECHL = "bloechl"               # Tetrahedron with Blöchl corrections (ISMEAR=-5)
    MP = "mp"                         # Methfessel-Paxton (ISMEAR=N)


class IBRIONMode(Enum):
    """
    Ionic relaxation algorithms.
    """
    NO_UPDATE = -1                     # No ionic movement
    MOLECULAR_DYNAMICS = 0            # Standard ab-initio MD
    QUASI_NEWTON = 1                  # Quasi-Newton (RMM-DIIS)
    CONJUGATE_GRADIENT = 2            # Conjugate Gradient
    DAMPED_MD = 3                     # Damped molecular dynamics
    FINITE_DIFF = 5                   # Finite differences (phonons)
    DFPT = 7                          # Density functional perturbation theory


class PrecisionLevel(Enum):
    """
    Precision settings affecting ENCUT, FFT grids, etc.
    """
    LOW = "low"
    MEDIUM = "medium"
    NORMAL = "normal"
    ACCURATE = "accurate"
    HIGH = "high"
    SINGLE = "single"


class KPointGenerationMode(Enum):
    """
    K-point generation strategies.
    """
    AUTOMATIC_MONKHORST = "monkhorst"     # Monkhorst-Pack grid
    GAMMA_CENTERED = "gamma"               # Gamma-centered Monkhorst-Pack
    LINE_MODE = "line"                    # Line mode for band structures
    EXPLICIT = "explicit"                 # Explicit k-point list


# Default values from VASP knowledge graph
DEFAULT_PRECISION = PrecisionLevel.NORMAL
DEFAULT_KSPACING = 0.5  # Angstrom^-1
DEFAULT_ENCUT_MULTIPLIER = 1.3  # Multiplier over POTCAR ENMAX


# Calculation default-specific parameters
CALC_TYPE_DEFAULTS = {
    CalculationType.STATIC: {
        "nsw": 0,
        "ibrion": -1,
        "isif": 2,
    },
    CalculationType.RELAXATION: {
        "nsw": 100,
        "ibrion": 2,
        "isif": 3,
        "ediffg": -0.02,
    },
    CalculationType.CELL_RELAXATION: {
        "nsw": 100,
        "ibrion": 2,
        "isif": 3,
        "ediffg": -0.02,
    },
    CalculationType.MOLECULAR_DYNAMICS: {
        "nsw": 10000,
        "ibrion": 0,
        "isif": 0,
        "tebeg": 300,
        "teend": 300,
        "potim": 1.0,
    },
    CalculationType.DOS: {
        "nsw": 0,
        "ibrion": -1,
        "isif": 2,
        "ismear": -5,
        "sigma": 0.05,
        "nedos": 2001,
    },
    CalculationType.BAND_STRUCTURE: {
        "nsw": 0,
        "ibrion": -1,
        "isif": 2,
        "icharg": 11,
    },
    CalculationType.OPTICAL: {
        "nsw": 0,
        "ibrion": -1,
        "isif": 2,
        "loptics": True,
        "cshift": 0.4,
    },
    CalculationType.GW: {
        "nsw": 0,
        "ibrion": -1,
        "isif": 2,
        "algo": "exact",
        "nbandsgw": 10,
        "encutgw": 1.0,
    },
    CalculationType.HYBRID: {
        "nsw": 100,
        "ibrion": 2,
        "isif": 3,
        "hfcalc": True,
        "aexx": 0.25,
    },
    CalculationType.METAGGA: {
        "nsw": 100,
        "ibrion": 2,
        "isif": 3,
        "metagga": "MBJ",
    },
}


# Functional-specific parameters
FUNCTIONAL_DEFAULTS = {
    FunctionalType.LDA: {
        "gga": None,
        "metagga": None,
    },
    FunctionalType.PBE: {
        "gga": "PE",
        "metagga": None,
    },
    FunctionalType.PW91: {
        "gga": "91",
        "metagga": None,
    },
    FunctionalType.RPBE: {
        "gga": "RP",
        "metagga": None,
    },
    FunctionalType.PBESOL: {
        "gga": "PS",
        "metagga": None,
    },
    FunctionalType.AM05: {
        "gga": "AM",
        "metagga": None,
    },
    FunctionalType.TPSS: {
        "gga": None,
        "metagga": "TPSS",
    },
    FunctionalType.MBJ: {
        "gga": None,
        "metagga": "MBJ",
    },
    FunctionalType.PBE0: {
        "hfcalc": True,
        "aexx": 0.25,
        "aggax": 0.75,
        "aggac": 0.75,
        "aldac": 0.75,
    },
    FunctionalType.HSE06: {
        "hfcalc": True,
        "aexx": 0.25,
        "hfscreen": 0.2,
    },
}


# Element categories for special handling
TRANSITION_METALS = [
    "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd",
    "La", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg"
]

RARE_EARTH_METALS = [
    "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho",
    "Er", "Tm", "Yb", "Lu"
]

MAGNETIC_ELEMENTS = ["Fe", "Co", "Ni", "Mn", "Cr", "Gd", "Dy"]
