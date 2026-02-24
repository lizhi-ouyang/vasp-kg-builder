"""
Neo4j Graph Interface
=====================
Connects to Neo4j knowledge graph to query VASP parameters,
pseudopotentials, and calculation recommendations.

Author: Matrix Agent
"""

from neo4j import GraphDatabase
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class VaspParameter:
    """Represents a VASP parameter from the knowledge graph."""
    name: str
    value: Any
    description: str
    category: str
    source: str  # "default", "calculation_type", "element_specific"


@dataclass
class PseudopotentialInfo:
    """Information about a pseudopotential."""
    element: str
    functional: str
    potcar_label: str
    path: str
    enmax: float
    enmin: float
    zval: float


class Neo4jInterface:
    """
    Interface to the Neo4j knowledge graph for VASP input generation.
    """
    
    def __init__(self, uri: str, username: str, password: str):
        """
        Initialize Neo4j connection.
        
        Args:
            uri: Neo4j connection URI (e.g., bolt://localhost:7687)
            username: Neo4j username
            password: Neo4j password
        """
        self.uri = uri
        self.username = username
        self.password = password
        self._driver = None
    
    def connect(self):
        """Establish connection to Neo4j."""
        try:
            self._driver = GraphDatabase.driver(
                self.uri, 
                auth=(self.username, self.password)
            )
            # Test connection
            with self._driver.session() as session:
                session.run("RETURN 1")
            logger.info(f"Connected to Neo4j at {self.uri}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self):
        """Close the Neo4j connection."""
        if self._driver:
            self._driver.close()
            self._driver = None
    
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    def is_connected(self) -> bool:
        """Check if connected to Neo4j."""
        if not self._driver:
            return False
        try:
            with self._driver.session() as session:
                session.run("RETURN 1")
            return True
        except:
            return False
    
    # ==================== Query Methods ====================
    
    def get_parameters_for_calculation(
        self, 
        calc_type: str,
        functional: str = "PBE"
    ) -> Dict[str, Any]:
        """
        Get recommended INCAR parameters for a calculation type.
        
        Args:
            calc_type: Calculation type (e.g., "relaxation", "static", "dos")
            functional: Exchange-correlation functional
            
        Returns:
            Dictionary of parameter name -> value
        """
        params = {}
        
        with self._driver.session() as session:
            # Query for calculation type specific parameters
            query = """
            MATCH (c:Category {name: 'Calculation_Types'})-[:BELONGS_TO]->(calc:Concept)
            WHERE calc.name CONTAINS $calc_type
            MATCH (calc)-[:RELATES]->(param:Concept)
            WHERE param.category = 'INCAR_Parameters'
            RETURN param.name as name, param.description as desc
            """
            result = session.run(query, calc_type=calc_type)
            
            for record in result:
                name = record['name']
                desc = record.get('desc', '')
                # Add to params with default value logic
                params[name] = self._get_default_value(name, desc)
        
        return params
    
    def get_functional_parameters(self, functional: str) -> Dict[str, Any]:
        """
        Get parameters specific to an exchange-correlation functional.
        
        Args:
            functional: Functional name (e.g., "PBE", "HSE06", "MBJ")
            
        Returns:
            Dictionary of parameter name -> value
        """
        params = {}
        
        with self._driver.session() as session:
            query = """
            MATCH (m:Concept {name: $functional})
            OPTIONAL MATCH (m)-[:RELATES]->(param:Concept)
            RETURN param.name as name, param.description as desc
            """
            result = session.run(query, functional=functional)
            
            for record in result:
                if record['name']:
                    name = record['name']
                    desc = record.get('desc', '')
                    params[name] = self._get_default_value(name, desc)
        
        return params
    
    def get_pseudopotential_for_element(
        self, 
        element: str, 
        functional: str = "PBE"
    ) -> Optional[PseudopotentialInfo]:
        """
        Get pseudopotential information for an element.
        
        Args:
            element: Element symbol (e.g., "Fe", "O")
            functional: Functional type
            
        Returns:
            PseudopotentialInfo or None
        """
        with self._driver.session() as session:
            # Query for element's pseudopotential
            query = """
            MATCH (elem:Concept {name: $element})
            OPTIONAL MATCH (elem)-[:BELONGS_TO]->(:Category {name: 'Pseudopotentials'})
            OPTIONAL MATCH (elem)-[:RELATES]->(pot:Concept)
            WHERE pot.name CONTAINS $functional OR pot.type = 'PAW_Potential'
            RETURN pot.name as label, pot.description as desc
            ORDER BY pot.name
            LIMIT 1
            """
            result = session.run(query, element=element, functional=functional)
            
            record = result.single()
            if record and record['label']:
                return PseudopotentialInfo(
                    element=element,
                    functional=functional,
                    potcar_label=record['label'],
                    path="",  # Will be set by POTCAR manager
                    enmax=520.0,  # Default fallback
                    enmin=350.0,
                    zval=self._get_zval(element)
                )
        
        return None
    
    def get_element_relations(self, element: str) -> Dict[str, List[str]]:
        """
        Get all relations for an element from the knowledge graph.
        
        Args:
            element: Element symbol
            
        Returns:
            Dictionary of relation_type -> list of related concepts
        """
        relations = {}
        
        with self._driver.session() as session:
            query = """
            MATCH (e:Concept {name: $element})-[r]->(n:Concept)
            RETURN type(r) as rel_type, collect(n.name) as related
            """
            result = session.run(query, element=element)
            
            for record in result:
                rel_type = record['rel_type']
                relations[rel_type] = record['related']
        
        return relations
    
    def search_concepts(self, pattern: str, limit: int = 10) -> List[Dict]:
        """
        Search for concepts matching a pattern.
        
        Args:
            pattern: Search pattern
            limit: Maximum results
            
        Returns:
            List of matching concept dictionaries
        """
        results = []
        
        with self._driver.session() as session:
            query = """
            MATCH (n:Concept)
            WHERE n.name CONTAINS $pattern OR n.description CONTAINS $pattern
            RETURN n.name as name, n.type as type, n.description as desc, n.category as category
            LIMIT $limit
            """
            result = session.run(query, pattern=pattern, limit=limit)
            
            for record in result:
                results.append({
                    'name': record['name'],
                    'type': record.get('type', ''),
                    'description': record.get('desc', ''),
                    'category': record.get('category', '')
                })
        
        return results
    
    def get_calculation_type_info(self, calc_type: str) -> Dict[str, Any]:
        """
        Get detailed information about a calculation type.
        
        Args:
            calc_type: Calculation type name
            
        Returns:
            Dictionary with calculation type information
        """
        info = {
            'name': calc_type,
            'description': '',
            'required_tags': [],
            'optional_tags': [],
            'recommended_functionals': []
        }
        
        with self._driver.session() as session:
            # Get description
            query = """
            MATCH (n:Concept {name: $calc_type})
            RETURN n.description as desc
            """
            result = session.run(query, calc_type=calc_type)
            record = result.single()
            if record:
                info['description'] = record.get('desc', '')
        
        return info
    
    def get_tag_dependencies(self, tag_name: str) -> List[str]:
        """
        Get tags that depend on or are relatedto a given tag.
        
        Args:
            tag_name: VASP tag name
            
        Returns:
            List of dependent tag names
        """
        dependencies = []
        
        with self._driver.session() as session:
            query = """
            MATCH (tag:Concept {name: $tag_name})-[r:RELATES|ONTOLOGY]->(dep:Concept)
            RETURN dep.name as name
            """
            result = session.run(query, tag_name=tag_name)
            
            for record in result:
                dependencies.append(record['name'])
        
        return dependencies
    
    def get_all_categories(self) -> List[str]:
        """Get all category names from the knowledge graph."""
        categories = []
        
        with self._driver.session() as session:
            query = """
            MATCH (c:Category)
            RETURN c.name as name
            ORDER BY name
            """
            result = session.run(query)
            
            for record in result:
                categories.append(record['name'])
        
        return categories
    
    def get_concepts_in_category(self, category: str) -> List[Dict]:
        """
        Get all concepts in a category.
        
        Args:
            category: Category name
            
        Returns:
            List of concept dictionaries
        """
        concepts = []
        
        with self._driver.session() as session:
            query = """
            MATCH (n:Concept {category: $category})
            RETURN n.name as name, n.type as type, n.description as desc
            ORDER BY name
            """
            result = session.run(query, category=category)
            
            for record in result:
                concepts.append({
                    'name': record['name'],
                    'type': record.get('type', ''),
                    'description': record.get('desc', '')
                })
        
        return concepts
    
    # ==================== Helper Methods ====================
    
    def _get_default_value(self, param_name: str, description: str) -> Any:
        """Determine default value for a parameter based on its name and description."""
        
        # Common parameter defaults
        defaults = {
            'ENCUT': 520.0,
            'EDIFF': 1e-4,
            'EDIFFG': -0.02,
            'NELM': 60,
            'NELMIN': 2,
            'NSW': 100,
            'ISMEAR': 1,
            'SIGMA': 0.2,
            'IBRION': 2,
            'ISIF': 3,
            'POTIM': 0.5,
            'LWAVE': False,
            'LCHARG': False,
            'LVTOT': False,
            'LELF': False,
            'ISPIN': 1,
            'MAGMOM': None,
            'PREC': 'Normal',
            'ALGO': 'Normal',
            'LREAL': False,
            'NBANDS': None,  # Calculated based on electrons
            'KSPACING': 0.5,
            'KGAMMA': True,
        }
        
        # Boolean parameters
        bool_params = [
            'LWAVE', 'LCHARG', 'LVTOT', 'LELF', 'LOPTICS', 'LHFCALC',
            'LSCALAPACK', 'LASPH', 'LNONCOLINEAR', 'LSORBIT'
        ]
        
        if param_name in defaults:
            return defaults[param_name]
        
        if param_name in bool_params:
            return False
        
        # Return None for parameters that need calculation
        return None
    
    def _get_zval(self, element: str) -> float:
        """Get default valence for an element."""
        # Common valence values
        zvals = {
            'H': 1, 'He': 2,
            'Li': 1, 'Be': 2, 'B': 3, 'C': 4, 'N': 5, 'O': 6, 'F': 7, 'Ne': 8,
            'Na': 1, 'Mg': 2, 'Al': 3, 'Si': 4, 'P': 5, 'S': 6, 'Cl': 7, 'Ar': 8,
            'K': 1, 'Ca': 2, 'Sc': 3, 'Ti': 4, 'V': 5, 'Cr': 6, 'Mn': 7, 'Fe': 8,
            'Co': 9, 'Ni': 10, 'Cu': 11, 'Zn': 12, 'Ga': 3, 'Ge': 4, 'As': 5,
            'Se': 6, 'Br': 7, 'Kr': 8, 'Rb': 1, 'Sr': 2, 'Y': 3, 'Zr': 4, 'Nb': 5,
            'Mo': 6, 'Tc': 7, 'Ru': 8, 'Rh': 9, 'Pd': 10, 'Ag': 11, 'Cd': 12,
            'In': 3, 'Sn': 4, 'Sb': 5, 'Te': 6, 'I': 7, 'Xe': 8
        }
        return zvals.get(element, 10.0)


class KnowledgeGraphFallback:
    """
    Fallback class when Neo4j is not available.
    Provides default values based on VASP knowledge graph ontology.
    """
    
    def __init__(self):
        self._connected = False
    
    def connect(self):
        """Simulate connection (always succeeds)."""
        self._connected = True
        logger.info("Using Knowledge Graph Fallback (no Neo4j connection)")
    
    def close(self):
        """Close connection."""
        self._connected = False
    
    def is_connected(self) -> bool:
        return self._connected
    
    def get_parameters_for_calculation(self, calc_type: str, functional: str = "PBE") -> Dict[str, Any]:
        """Return default parameters for calculation type."""
        from .enums import CALC_TYPE_DEFAULTS, FUNCTIONAL_DEFAULTS, CalculationType, FunctionalType
        
        params = {}
        
        # Get calculation type defaults
        calc_enum = None
        for ct in CalculationType:
            if ct.value == calc_type.lower():
                calc_enum = ct
                break
        
        if calc_enum and calc_enum in CALC_TYPE_DEFAULTS:
            params.update(CALC_TYPE_DEFAULTS[calc_enum])
        
        # Get functional defaults
        func_enum = None
        for ft in FunctionalType:
            if ft.value == functional.lower():
                func_enum = ft
                break
        
        if func_enum and func_enum in FUNCTIONAL_DEFAULTS:
            params.update(FUNCTIONAL_DEFAULTS[func_enum])
        
        return params
    
    def get_functional_parameters(self, functional: str) -> Dict[str, Any]:
        """Return functional-specific parameters."""
        from .enums import FUNCTIONAL_DEFAULTS, FunctionalType
        
        for ft in FunctionalType:
            if ft.value == functional.lower():
                if ft in FUNCTIONAL_DEFAULTS:
                    return FUNCTIONAL_DEFAULTS[ft]
                break
        
        return {}
    
    def search_concepts(self, pattern: str, limit: int = 10) -> List[Dict]:
        """Return empty search results."""
        return []
    
    def get_all_categories(self) -> List[str]:
        """Return default categories."""
        return [
            'Software', 'Input_Files', 'INCAR_Parameters', 'Algorithms',
            'Methods', 'File_Formats', 'Physics', 'Installation',
            'Parallelization', 'Pseudopotentials', 'Calculation_Types'
        ]


def create_kg_interface(
    uri: str = "neo4j://127.0.0.1:7687",
    username: str = "neo4j",
    password: str = "password",
    use_fallback: bool = True
) -> Neo4jInterface:
    """
    Factory function to create a knowledge graph interface.
    
    Args:
        uri: Neo4j URI
        username: Neo4j username
        password: Neo4j password
        use_fallback: If True, use fallback when Neo4j unavailable
        
    Returns:
        Neo4jInterface or KnowledgeGraphFallback
    """
    try:
        iface = Neo4jInterface(uri, username, password)
        iface.connect()
        return iface
    except Exception as e:
        logger.warning(f"Could not connect to Neo4j: {e}")
        if use_fallback:
            logger.info("Using fallback knowledge base")
            fallback = KnowledgeGraphFallback()
            fallback.connect()
            return fallback
        raise
