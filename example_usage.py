"""
Example usage script for VASP KG Builder.

This script demonstrates how to use the VASP Knowledge Graph Builder
to generate VASP input files from CIF crystal structures.
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vasp_kg_builder import (
    VaspInputGenerator,
    generate_vasp_inputs,
    CalculationType,
    FunctionalType,
    SpinMode,
    IBRIONMode,
    CIFParser,
    CrystalStructure
)


# Sample CIF for NaCl (Rock Salt) structure
NACL_CIF = """# NaCl CIF file (Rock Salt structure)
data_NaCl
_audit_creation_date              2024-01-01
_audit_creation_method            'generated'
_chemical_name                    'Sodium chloride'
_chemical_formula_sum             'Cl Na'
_symmetry_space_group_name_H-M     'F m -3 m'
_symmetry_Int_Tables_number        225
_symmetry_cell_setting             cubic
_cell_length_a                     5.6402
_cell_length_b                     5.6402
_cell_length_c                     5.6402
_cell_angle_alpha                  90.0000
_cell_angle_beta                   90.0000
_cell_angle_gamma                  90.0000
loop_
_symmetry_equiv_pos_as_xyz
  'x, y, z'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Na1 Na 0.00000 0.00000 0.00000
Cl1 Cl 0.50000 0.50000 0.50000
"""


# Sample CIF for TiO2 (Rutile) structure
TIO2_CIF = """# TiO2 CIF file (Rutile structure)
data_TiO2
_audit_creation_date              2024-01-01
_chemical_name                    'Titanium dioxide'
_chemical_formula_sum             'O2 Ti'
_symmetry_space_group_name_H-M     'P 42/m n m'
_symmetry_Int_Tables_number        136
_cell_length_a                     4.5933
_cell_length_b                     4.5933
_cell_length_c                     2.9591
_cell_angle_alpha                  90.0000
_cell_angle_beta                   90.0
_cell_angle_gamma                  90.0
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Ti1 Ti 0.00000 0.00000 0.00000
O1  O  0.30480 0.30480 0.00000
"""


def example_basic_usage():
    """Basic usage example - generate static calculation inputs."""
    print("=" * 60)
    print("Example 1: Basic Static Calculation")
    print("=" * 60)
    
    # Method 1: Using convenience function
    print("\n--- Method 1: Convenience function ---")
    output_dir = "example_outputs/static_calc"
    paths = generate_vasp_inputs(
        cif_path=None,
        cif_string=NACL_CIF,
        output_dir=output_dir,
        calc_type="static",
        functional="PBE"
    )
    print(f"Generated files:")
    for name, path in paths.items():
        print(f"  {name}: {path}")
    
    # Method 2: Using generator class
    print("\n--- Method 2: Generator class ---")
    generator = VaspInputGenerator()
    generator.generate_from_cif(
        cif_string=NACL_CIF,
        calc_type=CalculationType.STATIC,
        functional=FunctionalType.PBE
    )
    print(generator.get_input_summary())
    paths2 = generator.write_all("example_outputs/static_calc_2")
    print(f"Files written to: {output_dir}")


def example_relaxation():
    """Generate relaxation calculation inputs."""
    print("\n" + "=" * 60)
    print("Example 2: Ionic Relaxation Calculation")
    print("=" * 60)
    
    generator = VaspInputGenerator()
    input_set = generator.generate_from_cif(
        cif_string=TIO2_CIF,
        calc_type=CalculationType.RELAXATION,
        functional=FunctionalType.PBE,
        encut=500,  # eV
        isif=3,  # Full cell relaxation
        ibrion=IBRIONMode.CONJUGATE_GRADIENT,
        ismear=1,
        sigma=0.05
    )
    
    print(f"Calculation type: {input_set.incar.calculation_type.value}")
    print(f"Functional: {input_set.incar.functional.value}")
    print(f"ENCUT: {input_set.incar.encut} eV")
    print(f"IBRION: {input_set.incar.ibrion.name}")
    print(f"ISIF: {input_set.incar.isif}")
    
    paths = generator.write_all("example_outputs/relaxation")
    print(f"\nFiles written to: example_outputs/relaxation/")


def example_spin_polarized():
    """Generate spin-polarized calculation inputs (e.g., for magnetic materials)."""
    print("\n" + "=" * 60)
    print("Example 3: Spin-Polarized Calculation (Magnetic)")
    print("=" * 60)
    
    # Example with Fe (ferromagnetic)
    FE_CIF = """data_Fe
_chemical_name                    'Iron'
_chemical_formula_sum             'Fe'
_symmetry_space_group_name_H-M     'I m -3 m'
_cell_length_a                     2.8665
_cell_length_b                     2.8665
_cell_length_c                     2.8665
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Fe1 Fe 0.00000 0.00000 0.00000
"""
    
    generator = VaspInputGenerator()
    generator.generate_from_cif(
        cif_string=FE_CIF,
        calc_type=CalculationType.RELAXATION,
        functional=FunctionalType.PBE,
        spin_mode=SpinMode.COLLINEAR,
        magmom=[2.5],  # Initial magnetic moment
        encut=450
    )
    
    print("Spin-polarized calculation configured:")
    print(f"  ISPIN: {generator.incar_params.ispin}")
    print(f"  MAGMOM: {generator.incar_params.magmom}")
    
    paths = generator.write_all("example_outputs/spin_polarized")
    print(f"\nFiles written to: example_outputs/spin_polarized/")


def example_dos_calculation():
    """Generate density of states (DOS) calculation inputs."""
    print("\n" + "=" * 60)
    print("Example 4: DOS Calculation")
    print("=" * 60)
    
    generator = VaspInputGenerator()
    generator.generate_from_cif(
        cif_string=NACL_CIF,
        calc_type=CalculationType.DOS,
        functional=FunctionalType.PBE,
        nedos=2000,  # DOS points
        ismear=0,    # Gaussian smearing for DOS
        sigma=0.05
    )
    
    print("DOS calculation configured:")
    print(f"  NEDOS: {generator.incar_params.nedos}")
    print(f"  ISMEAR: {generator.incar_params.ismear}")
    print(f"  SIGMA: {generator.incar_params.sigma}")
    
    paths = generator.write_all("example_outputs/dos_calc")
    print(f"\nFiles written to: example_outputs/dos_calc/")


def example_hse06_calculation():
    """Generate HSE06 hybrid functional calculation."""
    print("\n" + "=" * 60)
    print("Example 5: HSE06 Hybrid Functional")
    print("=" * 60)
    
    generator = VaspInputGenerator()
    generator.generate_from_cif(
        cif_string=NACL_CIF,
        calc_type=CalculationType.STATIC,
        functional=FunctionalType.HSE06,
        encut=400
    )
    
    print(f"Functional: {generator.incar_params.functional.value}")
    print(f"GGA setting: {generator.incar_params.to_dict().get('GGA', 'N/A')}")
    
    paths = generator.write_all("example_outputs/hse06_calc")
    print(f"\nFiles written to: example_outputs/hse06_calc/")


def example_show_files():
    """Show example generated file contents."""
    print("\n" + "=" * 60)
    print("Example 6: File Contents Preview")
    print("=" * 60)
    
    generator = VaspInputGenerator()
    generator.generate_from_cif(
        cif_string=NACL_CIF,
        calc_type=CalculationType.RELAXATION,
        functional=FunctionalType.PBE
    )
    
    print("\n--- INCAR ---")
    print(generator.get_incar_string())
    
    print("\n--- POSCAR ---")
    print(generator.get_poscar_string())
    
    print("\n--- KPOINTS ---")
    print(generator.get_kpoints_string())


def example_custom_parameters():
    """Example of using custom parameters."""
    print("\n" + "=" * 60)
    print("Example 7: Custom Parameters")
    print("=" * 60)
    
    # Create custom configuration
    from vasp_kg_builder import VaspGeneratorConfig
    
    config = VaspGeneratorConfig(
        neo4j_uri="neo4j://127.0.0.1:7687",
        neo4j_user="neo4j",
        neo4j_password="password",
        default_functional=FunctionalType.PBE,
        default_calc_type=CalculationType.STATIC,
        encut_multiplier=1.5,
        kpoint_density_static=0.04,  # Higher density
    )
    
    generator = VaspInputGenerator(config)
    generator.generate_from_cif(
        cif_string=NACL_CIF,
        calc_type=CalculationType.STATIC,
        functional=FunctionalType.PBE
    )
    
    print(f"Using custom config:")
    print(f"  ENCUT multiplier: {config.encut_multiplier}")
    print(f"  K-point density: {config.kpoint_density_static} Angstrom^-1")
    print(f"  Generated ENCUT: {generator.incar_params.encut} eV")


if __name__ == "__main__":
    # Create example outputs directory
    os.makedirs("example_outputs", exist_ok=True)
    
    # Run all examples
    example_basic_usage()
    example_relaxation()
    example_spin_polarized()
    example_dos_calculation()
    example_hse06_calculation()
    example_show_files()
    example_custom_parameters()
    
    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)
