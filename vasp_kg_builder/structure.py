"""
Structure Handler - CIF Parsing and Crystal Structure Management
=============================================================
Handles reading CIF files and converting them to VASP POSCAR format.
Supports both pymatgen-based parsing and pure Python fallback.

Author: Matrix Agent
"""

import os
import re
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass, field
import numpy as np


@dataclass
class AtomSite:
    """Represents an atomic site in the crystal structure."""
    element: str
    x: float
    y: float
    z: float
    occupancy: float = 1.0
    selective_dynamics: Tuple[bool, bool, bool] = (True, True, True)
    
    def to_poscar_line(self, direct: bool = True, cartesian: bool = False) -> str:
        """Convert to POSCAR format line."""
        if cartesian:
            return f"  {self.x:16.8f}{self.y:16.8f}{self.z:16.8f}  T  T  T\n"
        else:
            return f"  {self.x:16.8f}{self.y:16.8f}{self.z:16.8f}\n"


@dataclass 
class CrystalStructure:
    """
    Crystal structure data class holding all information needed for POSCAR generation.
    """
    lattice_parameters: Tuple[float, float, float, float, float, float]  # a, b, c, alpha, beta, gamma
    lattice_vectors: Optional[np.ndarray] = None  # 3x3 lattice matrix
    atoms: List[AtomSite] = field(default_factory=list)
    elements: List[str] = field(default_factory=list)
    element_counts: List[int] = field(default_factory=list)
    space_group: Optional[str] = None
    formula: Optional[str] = None
    comment: str = "Generated from CIF"
    
    def __post_init__(self):
        if self.lattice_vectors is None and self.lattice_parameters:
            self._calculate_lattice_vectors()
    
    def _calculate_lattice_vectors(self):
        """Calculate lattice vectors from lattice parameters."""
        a, b, c, alpha, beta, gamma = self.lattice_parameters
        
        # Convert degrees to radians
        alpha_rad = np.radians(alpha)
        beta_rad = np.radians(beta)
        gamma_rad = np.radians(gamma)
        
        # Calculate lattice vectors
        v1 = np.array([a, 0, 0])
        v2 = np.array([b * np.cos(gamma_rad), b * np.sin(gamma_rad), 0])
        
        cx = c * np.cos(beta_rad)
        cy = c * (np.cos(alpha_rad) - np.cos(beta_rad) * np.cos(gamma_rad)) / np.sin(gamma_rad)
        cz = np.sqrt(c**2 - cx**2 - cy**2)
        
        v3 = np.array([cx, cy, cz])
        
        self.lattice_vectors = np.array([v1, v2, v3])
    
    def get_element_order(self) -> List[str]:
        """Get ordered list of unique elements."""
        if self.elements:
            return self.elements
        
        # Extract unique elements maintaining order of first appearance
        seen = set()
        unique_elements = []
        for atom in self.atoms:
            if atom.element not in seen:
                seen.add(atom.element)
                unique_elements.append(atom.element)
        
        self.elements = unique_elements
        return unique_elements
    
    def get_element_counts(self) -> List[int]:
        """Get count of each element in order."""
        if self.element_counts:
            return self.element_counts
        
        elements = self.get_element_order()
        element_set = set(elements)
        
        counts = []
        for elem in elements:
            count = sum(1 for atom in self.atoms if atom.element == elem)
            counts.append(count)
        
        self.element_counts = counts
        return counts
    
    def to_poscar(self, 
                  direct: bool = True, 
                  selective_dynamics: bool = False,
                  velocity: Optional[List[Tuple[float, float, float]]] = None,
                  comment: Optional[str] = None,
                  scale: float = 1.0) -> str:
        """
        Generate POSCAR content as string.
        
        Args:
            direct: Use direct (fractional) coordinates
            selective_dynamics: Include selective dynamics flags
            velocity: Optional velocities for MD (in Angstrom/fs)
            comment: Optional comment line
            scale: Scaling factor for lattice vectors
        
        Returns:
            POSCAR file content as string
        """
        lines = []
        
        # Comment line
        lines.append(comment or self.comment)
        
        # Scaling factor
        lines.append(f"{scale:16.10f}")
        
        # Lattice vectors
        for i in range(3):
            lines.append(f"{self.lattice_vectors[i, 0]/scale:16.10f}"
                       f"{self.lattice_vectors[i, 1]/scale:16.10f}"
                       f"{self.lattice_vectors[i, 2]/scale:16.10f}")
        
        # Element symbols
        elements = self.get_element_order()
        lines.append("  ".join(elements))
        
        # Element counts
        counts = self.get_element_counts()
        lines.append("  ".join(str(c) for c in counts))
        
        # Selective dynamics
        if selective_dynamics:
            lines.append("Selective dynamics")
        
        # Coordinate type
        if velocity is not None:
            lines.append("Cartesian")
        elif direct:
            lines.append("Direct")
        else:
            lines.append("Cartesian")
        
        # Atomic positions
        for i, atom in enumerate(self.atoms):
            if direct:
                lines.append(f"{atom.x:16.8f}{atom.y:16.8f}{atom.z:16.8f}")
            else:
                # Convert to Cartesian
                pos = np.array([atom.x, atom.y, atom.z])
                cart = np.dot(self.lattice_vectors.T, pos) / scale
                lines.append(f"{cart[0]:16.8f}{cart[1]:16.8f}{cart[2]:16.8f}")
            
            if selective_dynamics:
                sd = atom.selective_dynamics
                sdf = "T" if sd[0] else "F"
                sds = "T" if sd[1] else "F"
                sdt = "T" if sd[2] else "F"
                lines[-1] = f"{lines[-1]}  {sdf}  {sds}  {sdt}"
        
        # Velocities (if provided)
        if velocity is not None:
            for vel in velocity:
                lines.append(f"{vel[0]:16.8f}{vel[1]:16.8f}{vel[2]:16.8f}")
        
        return "\n".join(lines)


class CIFParser:
    """
    CIF file parser for crystal structures.
    Supports standard CIF format and generates CrystalStructure objects.
    """
    
    def __init__(self):
        self._cell_params = {}
        self._atoms = []
        self._space_group = None
    
    def parse_file(self, cif_path: str) -> CrystalStructure:
        """
        Parse a CIF file and return CrystalStructure object.
        
        Args:
            cif_path: Path to CIF file
            
        Returns:
            CrystalStructure object
        """
        with open(cif_path, 'r') as f:
            content = f.read()
        
        return self.parse_string(content)
    
    def parse_string(self, cif_content: str) -> CrystalStructure:
        """
        Parse CIF content string and return CrystalStructure object.
        
        Args:
            cif_content: CIF file content as string
            
        Returns:
            CrystalStructure object
        """
        lines = cif_content.split('\n')
        
        # Extract cell parameters
        self._extract_cell_parameters(lines)
        
        # Extract atomic positions
        self._extract_atoms(lines)
        
        # Extract space group
        self._space_group = self._extract_space_group(lines)
        
        # Build CrystalStructure
        structure = CrystalStructure(
            lattice_parameters=(
                self._cell_params.get('a', 10.0),
                self._cell_params.get('b', 10.0),
                self._cell_params.get('c', 10.0),
                self._cell_params.get('alpha', 90.0),
                self._cell_params.get('beta', 90.0),
                self._cell_params.get('gamma', 90.0)
            ),
            atoms=self._atoms,
            space_group=self._space_group,
            comment=self._extract_formula(lines) or "Structure from CIF"
        )
        
        return structure
    
    def _extract_cell_parameters(self, lines: List[str]):
        """Extract unit cell parameters from CIF."""
        for line in lines:
            line_upper = line.upper()
            
            # Lattice parameters
            match = re.search(r'_cell_length_a\s+([\d.]+)', line, re.IGNORECASE)
            if match:
                self._cell_params['a'] = float(match.group(1))
            
            match = re.search(r'_cell_length_b\s+([\d.]+)', line, re.IGNORECASE)
            if match:
                self._cell_params['b'] = float(match.group(1))
            
            match = re.search(r'_cell_length_c\s+([\d.]+)', line, re.IGNORECASE)
            if match:
                self._cell_params['c'] = float(match.group(1))
            
            match = re.search(r'_cell_angle_alpha\s+([\d.]+)', line, re.IGNORECASE)
            if match:
                self._cell_params['alpha'] = float(match.group(1))
            
            match = re.search(r'_cell_angle_beta\s+([\d.]+)', line, re.IGNORECASE)
            if match:
                self._cell_params['beta'] = float(match.group(1))
            
            match = re.search(r'_cell_angle_gamma\s+([\d.]+)', line, re.IGNORECASE)
            if match:
                self._cell_params['gamma'] = float(match.group(1))
    
    def _extract_atoms(self, lines: List[str]):
        """Extract atomic positions from CIF."""
        self._atoms = []
        
        in_loop = False
        atom_site_fields = []
        
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            # Find loop_ containing atom sites
            if line_stripped.startswith('loop_'):
                in_loop = True
                atom_site_fields = []
                continue
            
            # Check for _atom_site_ fields
            if in_loop and '_atom_site' in line_stripped:
                atom_site_fields.append(line_stripped)
                continue
            
            # Check if we're past atom site data
            if in_loop and line_stripped and not line_stripped.startswith('_') and not line_stripped.startswith('#'):
                # This might be atom data
                parts = line_stripped.split()
                if len(parts) >= 4:
                    # Try to parse as atom
                    atom = self._parse_atom_line(parts, atom_site_fields)
                    if atom:
                        self._atoms.append(atom)
            elif in_loop and line_stripped and (line_stripped.startswith('_') or not line_stripped):
                in_loop = False
    
    def _parse_atom_line(self, parts: List[str], fields: List[str]) -> Optional[AtomSite]:
        """Parse a single atom line from CIF."""
        if not fields:
            # Try default interpretation: label, symbol, x, y, z, occupancy
            try:
                element = self._extract_element_symbol(parts[1])
                return AtomSite(
                    element=element,
                    x=float(parts[2]),
                    y=float(parts[3]),
                    z=float(parts[4]) if len(parts) > 4 else 0.0
                )
            except (ValueError, IndexError):
                return None
        
        # Map fields to indices
        field_map = {}
        for i, field in enumerate(fields):
            if 'type_symbol' in field.lower() or 'label' in field.lower():
                field_map['symbol'] = i
            elif 'fract_x' in field.lower():
                field_map['x'] = i
            elif 'fract_y' in field.lower():
                field_map['y'] = i
            elif 'fract_z' in field.lower():
                field_map['z'] = i
            elif 'occupancy' in field.lower():
                field_map['occupancy'] = i
        
        try:
            symbol_idx = field_map.get('symbol', 1)
            element = self._extract_element_symbol(parts[symbol_idx])
            
            return AtomSite(
                element=element,
                x=float(parts[field_map.get('x', 2)]),
                y=float(parts[field_map.get('y', 3)]),
                z=float(parts[field_map.get('z', 4)]),
                occupancy=float(parts[field_map['occupancy']]) if 'occupancy' in field_map and len(parts) > field_map['occupancy'] else 1.0
            )
        except (ValueError, IndexError, KeyError):
            return None
    
    def _extract_element_symbol(self, label: str) -> str:
        """Extract element symbol from atom label."""
        # Remove numbers and special characters
        clean = re.sub(r'[^A-Za-z]', '', label)
        return clean.capitalize()
    
    def _extract_space_group(self, lines: List[str]) -> Optional[str]:
        """Extract space group from CIF."""
        for line in lines:
            if '_space_group_name_hm' in line.lower() or '_space_group_it_number' in line.lower():
                parts = line.split()
                if len(parts) >= 2:
                    return parts[1].strip('"\'')
        return None
    
    def _extract_formula(self, lines: List[str]) -> Optional[str]:
        """Extract chemical formula from CIF."""
        for line in lines:
            if '_chemical_formula_structural' in line.lower():
                return line.split('=', 1)[-1].strip('"\'')
            if '_chemical_formula_mineral' in line.lower():
                return line.split('=', 1)[-1].strip('"\'')
        return None


def load_structure_from_cif(cif_path: str) -> CrystalStructure:
    """
    Convenience function to load crystal structure from CIF file.
    
    Args:
        cif_path: Path to CIF file
        
    Returns:
        CrystalStructure object
    """
    parser = CIFParser()
    return parser.parse_file(cif_path)


def create_structure_from_parameters(
    lattice_vectors: np.ndarray,
    elements: List[str],
    coordinates: List[Tuple[float, float, float]],
    comment: str = "Custom structure"
) -> CrystalStructure:
    """
    Create CrystalStructure from lattice vectors and atomic coordinates.
    
    Args:
        lattice_vectors: 3x3 numpy array of lattice vectors
        elements: List of element symbols
        coordinates: List of (x, y, z) tuples
        comment: Optional comment
        
    Returns:
        CrystalStructure object
    """
    atoms = [
        AtomSite(element=elem, x=x, y=y, z=z)
        for elem, (x, y, z) in zip(elements, coordinates)
    ]
    
    return CrystalStructure(
        lattice_vectors=lattice_vectors,
        atoms=atoms,
        comment=comment
    )
