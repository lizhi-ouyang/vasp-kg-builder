# VASP Knowledge Graph Builder

<p align="center">
  <a href="https://pypi.org/project/vasp-kg-builder/">
    <img src="https://img.shields.io/pypi/v/vasp-kg-builder.svg" alt="PyPI Version">
  </a>
  <a href="https://pypi.org/project/vasp-kg-builder/">
    <img src="https://img.shields.io/pypi/pyversions/vasp-kg-builder.svg" alt="Python Versions">
  </a>
  <a href="https://opensource.org/licenses/MIT">
    <img src="https://img.shields.io/pypi/l/vasp-kg-builder.svg" alt="License: MIT">
  </a>
</p>

VASP Knowledge Graph Builder is a Python library that generates VASP input files from CIF crystal structures using a knowledge graph ontology stored in Neo4j.

## Features

- **CIF Parsing**: Parse crystallographic information files (CIF) into structured data
- **Knowledge Graph Integration**: Query Neo4j database for calculation parameters based on ontology
- **Automatic Input Generation**: Generate all required VASP input files:
  - INCAR (calculation parameters)
  - POSCAR (crystal structure)
  - KPOINTS (k-point mesh)
  - POTCAR (pseudopotentials)
- **Multiple Calculation Types**: Support for static, relaxation, MD, DOS, band structure, and more
- **Functional Support**: LDA, GGA-PBE, PW91, HSE06, and other functionals
- **Spin-Polarized Calculations**: Configure magnetic materials with ease
- **Fallback Mode**: Works without Neo4j using built-in parameter database

## Installation

### From PyPI (recommended)

```bash
pip install vasp-kg-builder
```

### From source

```bash
git clone https://github.com/matrixagent/vasp-kg-builder.git
cd vasp-kg-builder
pip install .
```

### Development installation

```bash
pip install -e ".[dev]"
```

## Quick Start

### Basic Usage

```python
from vasp_kg_builder import VaspInputGenerator, CalculationType, FunctionalType

# Generate VASP inputs from CIF string
generator = VaspInputGenerator()
generator.generate_from_cif(
    cif_path="structure.cif",  # or cif_string="..."
    calc_type=CalculationType.STATIC,
    functional=FunctionalType.PBE
)

# Write all input files
generator.write_all("calculation_directory")
```

### Convenience Function

```python
from vasp_kg_builder import generate_vasp_inputs

# One-liner for common cases
paths = generate_vasp_inputs(
    cif_path="structure.cif",
    output_dir="relaxation_calc",
    calc_type="relaxation",
    functional="pbe"
)

print(f"Generated: {list(paths.keys())}")
```

### Configuration

```python
from vasp_kg_builder import VaspInputGenerator, VaspGeneratorConfig

# Custom configuration
config = VaspGeneratorConfig(
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="your_password",
    default_functional=FunctionalType.HSE06,
    encut_multiplier=1.5,
    kpoint_density_static=0.04,
)

generator = VaspInputGenerator(config)
```

## Supported Calculation Types

| Type | Description |
|------|-------------|
| `STATIC` | Single point energy calculation |
| `RELAXATION` | Ionic position optimization |
| `MOLECULAR_DYNAMICS` | Ab-initio MD |
| `DOS` | Density of States |
| `BAND_STRUCTURE` | Electronic band structure |
| `GW` | GW quasiparticle calculations |
| `NEB` | Nudged Elastic Band |

## Supported Functionals

- **LDA**: Local Density Approximation
- **GGA-PBE**: Perdew-Burke-Ernzerhof
- **GGA-PW91**: Perdew-Wang 1991
- **GGA-RPBE**: Revised PBE
- **GGA-PBESOL**: PBE for solids
- **Meta-GGA**: TPSS, M06L, MBJ
- **Hybrid**: PBE0, HSE06, B3LYP, Hartree-Fock

## Neo4j Configuration

The library can connect to a Neo4j knowledge graph to query calculation parameters. Set environment variables:

```bash
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="your_password"
```

Or pass directly to the generator:

```python
config = VaspGeneratorConfig(
    neo4j_uri="bolt://localhost:7687",
    neo4j_user="neo4j",
    neo4j_password="your_password"
)
```

If Neo4j is not available, the library automatically uses a built-in fallback database with common VASP parameters.

## Example Output

### INCAR
```
SYSTEM              = static calculation
GGA                 = PE
PREC                = Normal
ENCUT               = 400.0
EDIFF               = 1e-05
NELM                = 200
ISMEAR              = 1
SIGMA               = 0.05
```

### POSCAR
```
# Generated from structure.cif

5.6402
5.6402000000    0.0000000000    0.0000000000
0.0000000000    5.6402000000    0.0000000000
0.0000000000    0.0000000000    5.6402000000
Na Cl
1 1
Direct
0.0000000000    0.0000000000    0.0000000000
0.5000000000    0.5000000000    0.5000000000
```

## Requirements

- Python >= 3.8
- numpy >= 1.21.0
- neo4j >= 5.0.0

## License

MIT License - see LICENSE file for details.

## Author

Matrix Agent - info@matrixagent.dev

## Acknowledgments

This library integrates with VASP (Vienna Ab-initio Simulation Package), a computational materials physics software. VASP is developed by the Furthmüller group at the University of Graz, Austria.
