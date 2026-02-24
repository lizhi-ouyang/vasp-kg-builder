"""
Main VASP input generator module.
Integrates CIF parsing, knowledge graph queries, and VASP file generation.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Union

from .structure import CIFParser, CrystalStructure
from .graph import Neo4jInterface, KnowledgeGraphFallback
from .enums import (
    CalculationType, FunctionalType, SpinMode, SmearingType, 
    IBRIONMode, PrecisionLevel, CALC_TYPE_DEFAULTS
)
from .writers import (
    IncarParameters, IncarWriter, PoscarWriter, KpointsParameters,
    KpointsWriter, PotcarWriter, VaspInputSet
)


@dataclass
class VaspGeneratorConfig:
    """Configuration for VASP input generation."""
    # Connection settings
    neo4j_uri: str = "neo4j://127.0.0.1:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = ""
    use_knowledge_graph: bool = True
    
    # Default calculation settings
    default_functional: FunctionalType = FunctionalType.PBE
    default_calc_type: CalculationType = CalculationType.STATIC
    default_precision: PrecisionLevel = PrecisionLevel.NORMAL
    
    # ENCUT settings
    encut_multiplier: float = 1.5  # Multiply max ENMAX by this
    
    # K-point settings
    kpoint_density_static: float = 0.03  # Angstrom^-1
    kpoint_density_dos: float = 0.01
    kpoint_density_relax: float = 0.02
    kpoint_density_md: float = 0.1
    
    # VASP pseudopotential path
    vasp_pp_path: Optional[str] = None
    
    # Output settings
    output_dir: str = "vasp_inputs"


class VaspInputGenerator:
    """Main class for generating VASP input files from CIF structures.
    
    This class integrates:
    - CIF parsing for crystal structure input
    - Knowledge graph queries for calculation parameters
    - VASP input file generation (INCAR, POSCAR, KPOINTS, POTCAR)
    
    Example:
        >>> generator = VaspInputGenerator()
        >>> generator.generate_from_cif("structure.cif", calc_type="relaxation")
        >>> generator.write_all("calculation_directory")
    """
    
    def __init__(self, config: Optional[VaspGeneratorConfig] = None):
        self.config = config or VaspGeneratorConfig()
        
        # Initialize knowledge graph interface
        self.graph = None
        if self.config.use_knowledge_graph:
            try:
                self.graph = Neo4jInterface(
                    self.config.neo4j_uri,
                    self.config.neo4j_user,
                    self.config.neo4j_password
                )
                self.graph.connect()  # Try to connect
            except Exception as e:
                print(f"Warning: Could not connect to Neo4j: {e}")
                print("Using fallback parameter database.")
                self.graph = None
        
        # Use fallback if Neo4j not available
        if self.graph is None:
            self.graph = KnowledgeGraphFallback()
            
        # Current state
        self.structure: Optional[CrystalStructure] = None
        self.incar_params: Optional[IncarParameters] = None
        self.kpoints_params: Optional[KpointsParameters] = None
        self.input_set: Optional[VaspInputSet] = None
        
    def load_structure(self, cif_path: Optional[str] = None, 
                       cif_string: Optional[str] = None,
                       structure: Optional[CrystalStructure] = None) -> "VaspInputGenerator":
        """Load crystal structure from CIF file or string.
        
        Args:
            cif_path: Path to CIF file
            cif_string: CIF content as string
            structure: Pre-parsed CrystalStructure object
            
        Returns:
            Self for method chaining
        """
        if structure is not None:
            self.structure = structure
        elif cif_path is not None:
            parser = CIFParser()
            self.structure = parser.parse_file(cif_path)
        elif cif_string is not None:
            parser = CIFParser()
            self.structure = parser.parse_string(cif_string)
        else:
            raise ValueError("Must provide either cif_path, cif_string, or structure")
            
        return self
    
    def configure_calculation(
        self,
        calc_type: Optional[CalculationType] = None,
        functional: Optional[FunctionalType] = None,
        spin_mode: Optional[SpinMode] = None,
        encut: Optional[float] = None,
        kpoints_density: Optional[float] = None,
        **kwargs
    ) -> "VaspInputGenerator":
        """Configure calculation parameters.
        
        Args:
            calc_type: Type of calculation (static, relaxation, MD, etc.)
            functional: Exchange-correlation functional
            spin_mode: Spin polarization mode
            encut: Plane wave cutoff energy (eV)
            kpoints_density: K-point density (Angstrom^-1)
            **kwargs: Additional INCAR parameters
            
        Returns:
            Self for method chaining
        """
        # Use provided values or defaults from knowledge graph
        calc_type = calc_type or self.config.default_calc_type
        functional = functional or self.config.default_functional
        
        # Get parameters from knowledge graph
        graph_params = self.graph.get_parameters_for_calculation(
            calc_type.value, functional.value
        )
        
        # Start with defaults
        self.incar_params = IncarParameters(
            calculation_type=calc_type,
            functional=functional,
            electronic_precision=self.config.default_precision
        )
        
        # Apply knowledge graph parameters
        if graph_params:
            for key, value in graph_params.items():
                if hasattr(self.incar_params, key):
                    setattr(self.incar_params, key, value)
                    
        # Apply user overrides
        if encut:
            self.incar_params.encut = encut
        elif not self.incar_params.encut and self.structure:
            # Calculate ENCUT from POTCAR ENMAX values
            self.incar_params.encut = self._calculate_encut()
            
        # Configure spin
        if spin_mode:
            self.incar_params.spin_polarized = spin_mode != SpinMode.NON_SPIN_POLARIZED
            if spin_mode == SpinMode.COLLINEAR:
                self.incar_params.ispin = 2
                
        # Configure k-points
        self.kpoints_params = KpointsParameters()
        if kpoints_density:
            if calc_type == CalculationType.MD:
                self.kpoints_params.relaxation_density = kpoints_density * 10
            elif calc_type in (CalculationType.DOS, CalculationType.MESH_DOS):
                self.kpoints_params.dos_density = kpoints_density
            elif calc_type == CalculationType.RELAXATION:
                self.kpoints_params.relaxation_density = kpoints_density
            else:
                self.kpoints_params.static_density = kpoints_density
                
        # Apply additional kwargs
        for key, value in kwargs.items():
            if hasattr(self.incar_params, key):
                setattr(self.incar_params, key, value)
                
        return self
    
    def _calculate_encut(self) -> float:
        """Calculate ENCUT from POTCAR ENMAX values."""
        if not self.structure:
            return 400.0  # Default
            
        potcar_writer = PotcarWriter(self.config.default_functional)
        # elements is a List[str], use get_element_order() for unique elements
        elements = self.structure.get_element_order()
        return potcar_writer.get_recommended_encut(elements) * self.config.encut_multiplier
    
    def get_pseudopotential_info(self, element: str) -> Dict:
        """Get pseudopotential information for an element from knowledge graph."""
        return self.graph.get_pseudopotential_for_element(element)
    
    def generate_from_cif(
        self,
        cif_path: Optional[str] = None,
        cif_string: Optional[str] = None,
        calc_type: Union[str, CalculationType] = "static",
        functional: Union[str, FunctionalType] = "PBE",
        **kwargs
    ) -> VaspInputSet:
        """Generate complete VASP input from CIF.
        
        This is a convenience method that loads structure and configures
        calculation in one call.
        
        Args:
            cif_path: Path to CIF file
            cif_string: CIF content as string
            calc_type: Calculation type (static, relaxation, md, dos, etc.)
            functional: Exchange-correlation functional
            **kwargs: Additional parameters
            
        Returns:
            VaspInputSet with all input files
        """
        # Parse calculation type
        if isinstance(calc_type, str):
            calc_type = CalculationType(calc_type.lower())
        if isinstance(functional, str):
            functional = FunctionalType(functional.lower())
            
        # Load structure
        self.load_structure(cif_path=cif_path, cif_string=cif_string)
        
        # Configure calculation
        self.configure_calculation(
            calc_type=calc_type,
            functional=functional,
            **kwargs
        )
        
        # Create input set
        elements = self.structure.get_element_order()
        
        self.input_set = VaspInputSet(
            structure=self.structure,
            incar=self.incar_params,
            kpoints=self.kpoints_params,
            elements=elements,
            potcar_functional=functional
        )
        
        return self.input_set
    
    def write_all(self, output_dir: str) -> Dict[str, str]:
        """Write all VASP input files to directory.
        
        Args:
            output_dir: Directory to write files
            
        Returns:
            Dictionary mapping filename to full path
        """
        if not self.input_set:
            raise ValueError("No input set generated. Call generate_from_cif first.")
            
        os.makedirs(output_dir, exist_ok=True)
        
        # Write files
        self.input_set.write_all(output_dir)
        
        # Return paths
        return {
            "INCAR": os.path.join(output_dir, "INCAR"),
            "POSCAR": os.path.join(output_dir, "POSCAR"),
            "KPOINTS": os.path.join(output_dir, "KPOINTS"),
            "POTCAR": os.path.join(output_dir, "POTCAR"),
        }
    
    def get_incar_string(self) -> str:
        """Get INCAR content as string."""
        if not self.incar_params:
            raise ValueError("No INCAR parameters set. Call configure_calculation first.")
        writer = IncarWriter(self.incar_params)
        return writer.to_string()
    
    def get_poscar_string(self) -> str:
        """Get POSCAR content as string."""
        if not self.structure:
            raise ValueError("No structure loaded. Call load_structure first.")
        writer = PoscarWriter(self.structure)
        return writer.to_string()
    
    def get_kpoints_string(self) -> str:
        """Get KPOINTS content as string."""
        if not self.kpoints_params:
            raise ValueError("No k-points parameters set. Call configure_calculation first.")
        writer = KpointsWriter(
            self.kpoints_params, 
            self.structure,
            self.incar_params.calculation_type
        )
        return writer.to_string()
    
    def get_potcar_string(self) -> str:
        """Get POTCAR content as string."""
        if not self.structure:
            raise ValueError("No structure loaded. Call load_structure first.")
        writer = PotcarWriter(self.config.default_functional)
        elements = self.structure.get_element_order()
        
        # Write to temp and read back
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.potcar', delete=False) as f:
            writer.write(f.name, elements)
            with open(f.name) as rf:
                content = rf.read()
        os.unlink(f.name)
        return content
    
    def get_input_summary(self) -> str:
        """Get a summary of the generated inputs."""
        if not self.input_set:
            return "No input set generated."
            
        lines = [
            "=" * 50,
            "VASP INPUT GENERATION SUMMARY",
            "=" * 50,
            "",
            f"Structure: {self.structure.comment if self.structure else 'N/A'}",
            f"Formula: {self.structure.formula if self.structure else 'N/A'}",
            f"Elements: {', '.join(self.structure.get_element_order()) if self.structure else 'N/A'}",
            "",
            "Calculation Settings:",
            f"  Type: {self.incar_params.calculation_type.value}",
            f"  Functional: {self.incar_params.functional.value}",
            f"  ENCUT: {self.incar_params.encut} eV" if self.incar_params.encut else "  ENCUT: Auto",
            f"  Spin polarized: {self.incar_params.spin_polarized}",
            "",
            "K-points:",
            f"  Mode: {self.kpoints_params.mode}",
            f"  Grid: Auto-calculated from density",
            "",
        ]
        
        return "\n".join(lines)


def generate_vasp_inputs(
    cif_path: str,
    output_dir: str,
    calc_type: str = "static",
    functional: str = "PBE",
    **kwargs
) -> Dict[str, str]:
    """Convenience function to generate VASP inputs in one call.
    
    Example:
        >>> paths = generate_vasp_inputs(
        ...     cif_path="structure.cif",
        ...     output_dir="calc",
        ...     calc_type="relaxation",
        ...     functional="PBE"
        ... )
        
    Args:
        cif_path: Path to CIF file
        output_dir: Output directory
        calc_type: Calculation type
        functional: Exchange-correlation functional
        **kwargs: Additional parameters
        
    Returns:
        Dictionary of output file paths
    """
    generator = VaspInputGenerator()
    generator.generate_from_cif(
        cif_path=cif_path,
        calc_type=calc_type,
        functional=functional,
        **kwargs
    )
    return generator.write_all(output_dir)
