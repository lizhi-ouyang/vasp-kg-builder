"""
VASP input file writers for generating INCAR, POSCAR, KPOINTS, and POTCAR files.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from .enums import (
    CalculationType, FunctionalType, SpinMode, SmearingType, 
    IBRIONMode, PrecisionLevel
)
from .structure import CrystalStructure


@dataclass
class IncarParameters:
    """Container for all INCAR parameters."""
    # Calculation settings
    calculation_type: CalculationType = CalculationType.STATIC
    functional: FunctionalType = FunctionalType.PBE
    spin_polarized: bool = False
    relativistic: bool = False
    
    # Electronic structure
    electronic_precision: PrecisionLevel = PrecisionLevel.NORMAL
    encut: Optional[float] = None  # eV, if None will be auto-determined
    ediff: float = 1e-5
    ediffg: float = -0.02
    nelm: int = 200
    nelmin: int = 2
    ismear: int = 1  # 1 = Fermi, 0 = Gaussian
    sigma: float = 0.05
    
    # Ionic relaxation
    ionic_steps: int = 200
    ibrion: IBRIONMode = IBRIONMode.CONJUGATE_GRADIENT
    isif: int = 3  # Full relaxation (cell shape, volume, positions)
    nsw: int = 200
    
    # Spin settings
    ispin: int = 1  # 1 = no spin, 2 = spin polarized
    magmom: Optional[List[float]] = None
    
    # DFT+U settings
    ldaul: Optional[List[int]] = None  # U values for each element
    ldauu: Optional[List[float]] = None
    ldauj: Optional[List[float]] = None
    
    # Dipole correction
    idipol: int = 0
    ldipol: bool = False
    
    # Electronic minimization
    algo: str = "Fast"
    precfock: str = "Normal"
    
    # Density of states
    nedos: int = 2000
    isym: int = 0
    
    # Band structure
    lwannier90: bool = False
    
    # Advanced
    lreal: str = "Auto"
    addgrid: bool = False
    sigma_nk: float = 0.5
    
    def to_dict(self) -> Dict[str, str]:
        """Convert parameters to INCAR format dictionary."""
        lines = {}
        
        # Calculation type
        calc_type_map = {
            CalculationType.STATIC: "static",
            CalculationType.RELAXATION: "relax",
            CalculationType.MOLECULAR_DYNAMICS: "md",
            CalculationType.DOS: "static",
            CalculationType.BAND_STRUCTURE: "static",
            CalculationType.GW: "gw",
            CalculationType.NEB: "neb",
        }
        lines["SYSTEM"] = f"{calc_type_map.get(self.calculation_type, 'static')} calculation"
        
        # Functional - use try/except for missing functionals
        try:
            if self.functional == FunctionalType.LDA:
                lines["GGA"] = "PE"  # VASP's LDA uses PE (Perdew-Zunger)
            elif self.functional == FunctionalType.PBE:
                lines["GGA"] = "PE"
            elif self.functional == FunctionalType.PW91:
                lines["GGA"] = "91"
            elif self.functional == FunctionalType.HSE06:
                lines["GGA"] = "HSE06"
            elif self.functional == FunctionalType.HSE03:
                lines["GGA"] = "HSE03"
        except AttributeError:
            pass  # Skip if functional not recognized
            
        # Electronic precision
        prec_map = {
            PrecisionLevel.LOW: "Low",
            PrecisionLevel.NORMAL: "Normal",
            PrecisionLevel.HIGH: "High",
            PrecisionLevel.ACCURATE: "Accurate",
        }
        lines["PREC"] = prec_map.get(self.electronic_precision, "Normal")
        
        # ENCUT
        if self.encut is not None:
            lines["ENCUT"] = str(self.encut)
            
        # Electronic convergence
        lines["EDIFF"] = f"{self.ediff:g}"
        if self.calculation_type in (CalculationType.RELAXATION, CalculationType.MOLECULAR_DYNAMICS):
            lines["EDIFFG"] = f"{self.ediffg:g}"
        lines["NELM"] = str(self.nelm)
        lines["NELMIN"] = str(self.nelmin)
        
        # Smearing
        lines["ISMEAR"] = str(self.ismear)
        lines["SIGMA"] = str(self.sigma)
        
        # Ionic relaxation
        if self.calculation_type in (CalculationType.RELAXATION, CalculationType.MOLECULAR_DYNAMICS):
            ibrion_val = self.ibrion if isinstance(self.ibrion, int) else self.ibrion.value
            lines["IBRION"] = str(ibrion_val)
            lines["ISIF"] = str(self.isif)
            lines["NSW"] = str(self.nsw)
            
        # Spin
        if self.spin_polarized or self.ispin == 2:
            lines["ISPIN"] = "2"
            if self.magmom:
                lines["MAGMOM"] = " ".join(str(m) for m in self.magmom)
        else:
            lines["ISPIN"] = "1"
            
        # DFT+U
        if self.ldaul is not None:
            lines["LDAUL"] = " ".join(str(u) for u in self.ldaul)
        if self.ldauu is not None:
            lines["LDAUU"] = " ".join(str(u) for u in self.ldauu)
        if self.ldauj is not None:
            lines["LDAUJ"] = " ".join(str(u) for u in self.ldauj)
            
        # Dipole
        if self.ldipol:
            lines["LDIPOL"] = ".TRUE."
            lines["IDIPOL"] = str(self.idipol)
            
        # Algorithm
        lines["ALGO"] = self.algo
        lines["LREAL"] = self.lreal
        
        # DOS settings
        if self.calculation_type == CalculationType.DOS:
            lines["NEDOS"] = str(self.nedos)
            lines["ISYM"] = str(self.isym)
            
        # Additional flags
        if self.addgrid:
            lines["ADDGRID"] = ".TRUE."
            
        return lines
    
    @classmethod
    def from_dict(cls, d: Dict[str, str]) -> "IncarParameters":
        """Create IncarParameters from dictionary."""
        params = cls()
        
        # Parse calculation type
        if "SYSTEM" in d:
            sys_val = d["SYSTEM"].lower()
            if "static" in sys_val:
                params.calculation_type = CalculationType.STATIC
            elif "relax" in sys_val:
                params.calculation_type = CalculationType.RELAXATION
            elif "md" in sys_val:
                params.calculation_type = CalculationType.MOLECULAR_DYNAMICS
                
        # Parse functional
        if "GGA" in d:
            gga = d["GGA"].upper()
            if gga == "PE":
                params.functional = FunctionalType.PBE
            elif gga == "91":
                params.functional = FunctionalType.PW91
            elif gga == "BEEF":
                params.functional = FunctionalType.BEEF
            elif gga == "HSE03":
                params.functional = FunctionalType.HSE03
            elif gga == "HSE06":
                params.functional = FunctionalType.HSE06
                
        # Parse other parameters
        if "PREC" in d:
            prec_map = {"LOW": PrecisionLevel.LOW, "NORMAL": PrecisionLevel.NORMAL,
                       "HIGH": PrecisionLevel.HIGH, "ACCURATE": PrecisionLevel.ACCURATE}
            params.electronic_precision = prec_map.get(d["PREC"], PrecisionLevel.NORMAL)
            
        if "ENCUT" in d:
            params.encut = float(d["ENCUT"])
        if "EDIFF" in d:
            params.ediff = float(d["EDIFF"])
        if "NELM" in d:
            params.nelm = int(d["NELM"])
        if "ISMEAR" in d:
            params.ismear = int(d["ISMEAR"])
        if "SIGMA" in d:
            params.sigma = float(d["SIGMA"])
        if "ISPIN" in d:
            params.ispin = int(d["ISPIN"])
            params.spin_polarized = params.ispin == 2
        if "IBRION" in d:
            params.ibrion = IBRIONMode(int(d["IBRION"]))
        if "NSW" in d:
            params.nsw = int(d["NSW"])
            
        return params


class IncarWriter:
    """Writer for VASP INCAR file."""
    
    def __init__(self, parameters: Optional[IncarParameters] = None):
        self.parameters = parameters or IncarParameters()
        
    def write(self, filepath: str | Path) -> None:
        """Write INCAR file to disk."""
        lines = self.parameters.to_dict()
        
        with open(filepath, 'w') as f:
            f.write("# INCAR file generated by VASP KG Builder\n")
            f.write("# Auto-generated from CIF structure\n\n")
            
            for key, value in lines.items():
                f.write(f"{key:20s}= {value}\n")
                
    def to_string(self) -> str:
        """Convert to INCAR format string."""
        lines = self.parameters.to_dict()
        
        output = ["# INCAR file generated by VASP KG Builder",
                  "# Auto-generated from CIF structure", ""]
        
        for key, value in lines.items():
            output.append(f"{key:20s}= {value}")
            
        return "\n".join(output)


class PoscarWriter:
    """Writer for VASP POSCAR file."""
    
    def __init__(self, structure: CrystalStructure, 
                 selective_dynamics: bool = False):
        self.structure = structure
        self.selective_dynamics = selective_dynamics
        
    def write(self, filepath: str | Path) -> None:
        """Write POSCAR file to disk."""
        content = self.to_string()
        with open(filepath, 'w') as f:
            f.write(content)
            
    def to_string(self) -> str:
        """Convert to POSCAR format string."""
        lines = []
        
        # Comment line
        lines.append(f"# Generated from {self.structure.comment}")
        lines.append("")
        
        # Scaling factor (use first lattice parameter as scaling)
        lines.append(f"{self.structure.lattice_parameters[0]:.10f}")
        
        # Lattice vectors
        for a in self.structure.lattice_vectors:
            lines.append(f"{a[0]:16.10f}{a[1]:16.10f}{a[2]:16.10f}")
            
        # Element symbols
        elements = self.structure.get_element_order()
        lines.append(" ".join(elements))
        
        # Atom counts - get from element_counts or count atoms
        if self.structure.element_counts:
            counts = self.structure.element_counts
        else:
            # Count atoms by element
            from collections import Counter
            counts = list(Counter(self.structure.get_element_order()).values())
        lines.append(" ".join(str(c) for c in counts))
        
        # Coordinate type - default to Direct (fractional)
        lines.append("Direct")
        
        # Coordinates from atoms
        for atom in self.structure.atoms:
            lines.append(f"{atom.x:16.10f}{atom.y:16.10f}{atom.z:16.10f}")
                
        return "\n".join(lines)


@dataclass
class KpointsParameters:
    """Parameters for KPOINTS file generation."""
    # K-point generation mode
    mode: str = "automatic"  # automatic, gamma, monkhorst, line
    
    # Grid density
    kpx: int = 1
    kpy: int = 1
    kpz: int = 1
    
    # Shift
    shift_x: int = 0
    shift_y: int = 0
    shift_z: int = 0
    
    # For band structure (line mode)
    kpoints_line: List[Tuple[List[float], List[float]]] = field(default_factory=list)
    
    # Density for relaxations (typical values)
    relaxation_density: float = 0.02  # Angstrom^-1
    
    # Density for static calculations
    static_density: float = 0.03  # Angstrom^-1
    
    # Density for DOS calculations
    dos_density: float = 0.01  # Angstrom^-1
    
    def calculate_grid(self, lattice: List[List[float]], 
                       calc_type: CalculationType) -> Tuple[int, int, int]:
        """Calculate appropriate k-point grid based on lattice and calculation type."""
        import math
        
        # Calculate reciprocal lattice lengths
        def vec_length(v):
            return math.sqrt(sum(x*x for x in v))
            
        # Reciprocal lattice vectors (simplified)
        # For cubic: G = 2π/a
        a_len = vec_length(lattice[0])
        b_len = vec_length(lattice[1])
        c_len = vec_length(lattice[2])
        
        # Choose density based on calculation type
        if calc_type == CalculationType.MOLECULAR_DYNAMICS:
            density = 0.1  # Coarser for MD
        elif calc_type == CalculationType.DOS:
            density = self.dos_density
        elif calc_type == CalculationType.RELAXATION:
            density = self.relaxation_density
        else:
            density = self.static_density
            
        # Calculate k-points: k = density * a / 2π
        kx = max(1, int(round(density * a_len / (2 * math.pi))))
        ky = max(1, int(round(density * b_len / (2 * math.pi))))
        kz = max(1, int(round(density * c_len / (2 * math.pi))))
        
        # Ensure even numbers for Monkhorst-Pack
        if kx % 2 != 0:
            kx += 1
        if ky % 2 != 0:
            ky += 1
        if kz % 2 != 0:
            kz += 1
            
        return kx, ky, kz
        
    def to_dict(self) -> Dict[str, str]:
        """Convert to KPOINTS format dictionary."""
        return {
            "mode": self.mode,
            "kpx": self.kpx,
            "kpy": self.kpy,
            "kpz": self.kpz,
            "shift_x": self.shift_x,
            "shift_y": self.shift_y,
            "shift_z": self.shift_z,
        }


class KpointsWriter:
    """Writer for VASP KPOINTS file."""
    
    def __init__(self, parameters: Optional[KpointsParameters] = None,
                 structure: Optional[CrystalStructure] = None,
                 calc_type: CalculationType = CalculationType.STATIC):
        self.parameters = parameters or KpointsParameters()
        self.structure = structure
        self.calc_type = calc_type
        
    def write(self, filepath: str | Path) -> None:
        """Write KPOINTS file to disk."""
        content = self.to_string()
        with open(filepath, 'w') as f:
            f.write(content)
            
    def to_string(self) -> str:
        """Convert to KPOINTS format string."""
        lines = []
        
        lines.append("# KPOINTS file generated by VASP KG Builder")
        lines.append("")
        
        mode = self.parameters.mode.lower()
        
        if mode in ("automatic", "gamma", "monkhorst"):
            # Number of k-points (0 for automatic generation)
            lines.append("0")
            
            if mode == "automatic":
                lines.append("Auto")
            elif mode == "gamma":
                lines.append("Gamma")
            else:
                lines.append("Monkhorst-Pack")
                
            # Grid
            if self.structure:
                kpx, kpy, kpz = self.parameters.calculate_grid(
                    self.structure.lattice_vectors, self.calc_type
                )
            else:
                kpx, kpy, kpz = self.parameters.kpx, self.parameters.kpy, self.parameters.kpz
                
            lines.append(f"{kpx} {kpy} {kpz}")
            
            # Shift
            lines.append(f"{self.parameters.shift_x} {self.parameters.shift_y} {self.parameters.shift_z}")
            
        elif mode == "line":
            # Line mode for band structures
            lines.append(str(len(self.parameters.kpoints_line)))
            lines.append("Line-mode")
            lines.append("Rec")
            
            for start, end in self.parameters.kpoints_line:
                lines.append(f"{start[0]:10.6f} {start[1]:10.6f} {start[2]:10.6f}  ! {start[0]:.2f} {start[1]:.2f} {start[2]:.2f}")
                lines.append(f"{end[0]:10.6f} {end[1]:10.6f} {end[2]:10.6f}  ! {end[0]:.2f} {end[1]:.2f} {end[2]:.2f}")
                
        return "\n".join(lines)


@dataclass
class PotcarInfo:
    """Information about a pseudopotential."""
    element: str
    symbol: str
    atomic_mass: float
    enmax: float
    enmin: float
    functional: str
    val_electrons: int
    pspot_name: str
    
    def __str__(self) -> str:
        return f"{self.element} ({self.functional})"


class PotcarWriter:
    """Writer for VASP POTCAR file.
    
    Note: This writer generates the POTCAR header/metadata only.
    The actual POTCAR files must be obtained from VASP distribution
    and combined using this structure.
    """
    
    # Mapping of elements to POTCAR functional directories
    # This is a simplified version - in practice, you'd use actual POTCAR files
    ELEMENT_POTENTIALS = {
        # Example potentials (users should provide their own POTCAR files)
        # Format: element: (potential_name, functional, valence_electrons, recommended_enmax)
        "H":  ("H",   "PBE", 1, 250),
        "He": ("He",  "PBE", 2, 400),
        "Li": ("Li",  "PBE", 1, 250),
        "Be": ("Be",  "PBE", 2, 250),
        "B":  ("B",   "PBE", 3, 250),
        "C":  ("C",   "PBE", 4, 250),
        "N":  ("N",   "PBE", 5, 250),
        "O":  ("O",   "PBE", 6, 250),
        "F":  ("F",   "PBE", 7, 250),
        "Ne": ("Ne",  "PBE", 8, 400),
        "Na": ("Na",  "PBE", 1, 250),
        "Mg": ("Mg",  "PBE", 2, 250),
        "Al": ("Al",  "PBE", 3, 250),
        "Si": ("Si",  "PBE", 4, 250),
        "P":  ("P",   "PBE", 5, 250),
        "S":  ("S",   "PBE", 6, 250),
        "Cl": ("Cl",  "PBE", 7, 250),
        "Ar": ("Ar",  "PBE", 8, 400),
        "K":  ("K",   "PBE", 1, 250),
        "Ca": ("Ca",  "PBE", 2, 250),
        "Sc": ("Sc",  "PBE", 3, 250),
        "Ti": ("Ti",  "PBE", 4, 250),
        "V":  ("V",   "PBE", 5, 250),
        "Cr": ("Cr",  "PBE", 6, 250),
        "Mn": ("Mn",  "PBE", 7, 250),
        "Fe": ("Fe",  "PBE", 8, 250),
        "Co": ("Co",  "PBE", 9, 250),
        "Ni": ("Ni",  "PBE", 10, 250),
        "Cu": ("Cu",  "PBE", 11, 250),
        "Zn": ("Zn",  "PBE", 12, 250),
        "Ga": ("Ga",  "PBE", 3, 250),
        "Ge": ("Ge",  "PBE", 4, 250),
        "As": ("As",  "PBE", 5, 250),
        "Se": ("Se",  "PBE", 6, 250),
        "Br": ("Br",  "PBE", 7, 250),
        "Kr": ("Kr",  "PBE", 8, 400),
        "Rb": ("Rb",  "PBE", 1, 250),
        "Sr": ("Sr",  "PBE", 2, 250),
        "Y":  ("Y",   "PBE", 3, 250),
        "Zr": ("Zr",  "PBE", 4, 250),
        "Nb": ("Nb",  "PBE", 5, 250),
        "Mo": ("Mo",  "PBE", "PBE", 6, 250),
        "Tc": ("Tc",  "PBE", 7, 250),
        "Ru": ("Ru",  "PBE", 8, 250),
        "Rh": ("Rh",  "PBE", 9, 250),
        "Pd": ("Pd",  "PBE", 10, 250),
        "Ag": ("Ag",  "PBE", 11, 250),
        "Cd": ("Cd",  "PBE", 12, 250),
        "In": ("In",  "PBE", 3, 250),
        "Sn": ("Sn",  "PBE", 4, 250),
        "Sb": ("Sb",  "PBE", 5, 250),
        "Te": ("Te",  "PBE", 6, 250),
        "I":  ("I",   "PBE", 7, 250),
        "Xe": ("Xe",  "PBE", 8, 400),
        "Cs": ("Cs",  "PBE", 1, 250),
        "Ba": ("Ba",  "PBE", 2, 250),
        "La": ("La",  "PBE", 3, 250),
        "Ce": ("Ce",  "PBE", 4, 250),
        "Pr": ("Pr",  "PBE", 5, 250),
        "Nd": ("Nd",  "PBE", 6, 250),
        "Pm": ("Pm",  "PBE", 7, 250),
        "Sm": ("Sm",  "PBE", 8, 250),
        "Eu": ("Eu",  "PBE", 9, 250),
        "Gd": ("Gd",  "PBE", 10, 250),
        "Tb": ("Tb",  "PBE", 11, 250),
        "Dy": ("Dy",  "PBE", 12, 250),
        "Ho": ("Ho",  "PBE", 13, 250),
        "Er": ("Er",  "PBE", 14, 250),
        "Tm": ("Tm",  "PBE", 15, 250),
        "Yb": ("Yb",  "PBE", 16, 250),
        "Lu": ("Lu",  "PBE", 3, 250),
        "Hf": ("Hf",  "PBE", 4, 250),
        "Ta": ("Ta",  "PBE", 5, 250),
        "W":  ("W",   "PBE", 6, 250),
        "Re": ("Re",  "PBE", 7, 250),
        "Os": ("Os",  "PBE", 8, 250),
        "Ir": ("Ir",  "PBE", 9, 250),
        "Pt": ("Pt",  "PBE", 10, 250),
        "Au": ("Au",  "PBE", 11, 250),
        "Hg": ("Hg",  "PBE", 12, 250),
        "Tl": ("Tl",  "PBE", 3, 250),
        "Pb":("Pb",  "PBE", 4, 250),
        "Bi": ("Bi",  "PBE", 5, 250),
        "Po": ("Po",  "PBE", 6, 250),
        "At": ("At",  "PBE", 7, 250),
        "Rn": ("Rn",  "PBE", 8, 400),
    }
    
    def __init__(self, functional: FunctionalType = FunctionalType.PBE):
        self.functional = functional
        
    def get_potential_for_element(self, element: str) -> Optional[PotcarInfo]:
        """Get potential information for an element."""
        if element in self.ELEMENT_POTENTIALS:
            pot = self.ELEMENT_POTENTIALS[element]
            return PotcarInfo(
                element=element,
                symbol=pot[0],
                atomic_mass=0.0,  # Would need to look up
                enmax=pot[3],
                enmin=pot[3] * 0.75,
                functional=pot[1],
                val_electrons=pot[2],
                pspot_name=pot[0]
            )
        return None
        
    def write(self, filepath: str | Path, elements: List[str]) -> None:
        """Write POTCAR file.
        
        Note: This creates a placeholder file. In practice, you need to
        concatenate actual POTCAR files from VASP distribution.
        """
        lines = []
        
        # Generate header information
        functional_name = self.functional.name
        
        lines.append("# POTCAR file generated by VASP KG Builder")
        lines.append(f"# Functional: {functional_name}")
        lines.append("#")
        lines.append("# WARNING: This is a template file.")
        lines.append("# You must provide the actual POTCAR files from your VASP distribution.")
        lines.append("# The POTCAR files should be concatenated in the order of elements.")
        lines.append("#")
        lines.append("# Required elements:")
        lines.append(f"# {', '.join(elements)}")
        lines.append("#")
        
        # Show expected ENCUT
        enmax_values = []
        for elem in elements:
            info = self.get_potential_for_element(elem)
            if info:
                enmax_values.append(info.enmax)
                
        if enmax_values:
            max_enmax = max(enmax_values)
            lines.append(f"# Recommended ENCUT: {max_enmax} eV (based on highest ENMAX)")
            
        lines.append("")
        lines.append("# Template format - replace with actual POTCAR content")
        for elem in elements:
            info = self.get_potential_for_element(elem)
            if info:
                lines.append(f"# {elem}: ENMAX={info.enmax}, {info.functional}")
            else:
                lines.append(f"# {elem}: POTENTIAL NOT FOUND IN TEMPLATE")
                
        with open(filepath, 'w') as f:
            f.write("\n".join(lines))
            
    def get_recommended_encut(self, elements: List[str]) -> float:
        """Get recommended ENCUT based on elements."""
        enmax_values = []
        for elem in elements:
            info = self.get_potential_for_element(elem)
            if info:
                enmax_values.append(info.enmax)
                
        if enmax_values:
            return max(enmax_values)
        return 400.0  # Default fallback
        
    def generate_potcar_path(self, vasp_pp_path: str, elements: List[str]) -> List[str]:
        """Generate list of POTCAR file paths that need to be concatenated."""
        functional_suffix = ""
        if self.functional == FunctionalType.PBE:
            functional_suffix = "_PBE"
        elif self.functional == FunctionalType.LDA:
            functional_suffix = "_LDA"
        elif self.functional == FunctionalType.HSE06:
            functional_suffix = "_HSE06"
            
        paths = []
        for elem in elements:
            potcar_path = f"{vasp_pp_path}/{elem}{functional_suffix}/POTCAR"
            paths.append(potcar_path)
            
        return paths


@dataclass  
class VaspInputSet:
    """Complete set of VASP input files."""
    structure: CrystalStructure
    incar: IncarParameters
    kpoints: KpointsParameters
    
    elements: List[str]
    potcar_functional: FunctionalType = FunctionalType.PBE
    
    @property
    def encut(self) -> Optional[float]:
        """Get ENCUT from INCAR or calculate from POTCAR."""
        if self.incar.encut:
            return self.incar.encut
        # Would need to look up from POTCAR
        return None
    
    def write_all(self, output_dir: str) -> None:
        """Write all VASP input files to directory."""
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        # Write INCAR
        incar_writer = IncarWriter(self.incar)
        incar_writer.write(os.path.join(output_dir, "INCAR"))
        
        # Write POSCAR
        poscar_writer = PoscarWriter(self.structure)
        poscar_writer.write(os.path.join(output_dir, "POSCAR"))
        
        # Write KPOINTS
        kpoints_writer = KpointsWriter(
            self.kpoints, self.structure, 
            self.incar.calculation_type
        )
        kpoints_writer.write(os.path.join(output_dir, "KPOINTS"))
        
        # Write POTCAR (template)
        potcar_writer = PotcarWriter(self.potcar_functional)
        potcar_writer.write(os.path.join(output_dir, "POTCAR"), self.elements)
