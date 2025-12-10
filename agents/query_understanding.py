"""
Query Understanding Agent
Extracts intent, entities, filters, and required tables from user NL query
"""
import re
from typing import Dict, List, Any
from tools.schema_reader import schema_reader


class QueryUnderstandingAgent:
    def __init__(self):
        self.schema_reader = schema_reader
        
        # Keywords for different intents
        self.aggregation_keywords = ['total', 'sum', 'count', 'average', 'avg', 'max', 'min', 'number of']
        self.filter_keywords = ['where', 'with', 'having', 'in', 'last', 'recent', 'top', 'bottom']
        self.join_keywords = ['per', 'by', 'for each', 'grouped by', 'category', 'type']
    
    def understand(self, query: str) -> Dict[str, Any]:
        """
        Analyze user query and extract structured information
        
        Args:
            query: Natural language query from user
            
        Returns:
            Dictionary with intent, entities, filters, and required tables
        """
        query_lower = query.lower()
        
        # Extract intent
        intent = self._extract_intent(query_lower)
        
        # Extract entities (tables and columns)
        entities = self._extract_entities(query_lower)
        
        # Extract filters
        filters = self._extract_filters(query_lower)
        
        # Determine required tables
        required_tables = self._determine_tables(entities, query_lower)
        
        return {
            "original_query": query,
            "intent": intent,
            "entities": entities,
            "filters": filters,
            "required_tables": required_tables
        }
    
    def _extract_intent(self, query: str) -> str:
        """Determine the primary intent of the query"""
        # Destructive operations
        if any(keyword in query for keyword in ['remove', 'delete', 'drop', 'truncate', 'clear']):
            return "delete"
        elif any(keyword in query for keyword in ['update', 'modify', 'change', 'edit', 'set']):
            return "update"
        elif any(keyword in query for keyword in ['insert', 'add', 'create']):
            return "insert"
        # Read operations
        elif any(keyword in query for keyword in self.aggregation_keywords):
            return "aggregation"
        elif any(keyword in query for keyword in ['show', 'list', 'get', 'find', 'display']):
            return "retrieval"
        elif 'compare' in query or 'vs' in query or 'versus' in query:
            return "comparison"
        elif any(keyword in query for keyword in ['top', 'highest', 'lowest', 'best', 'worst']):
            return "ranking"
        else:
            return "retrieval"
    
    def _extract_entities(self, query: str) -> List[str]:
        """Extract entities (table/column references) from query"""
        entities = []
        
        # Common business entities mapped to tables/columns
        entity_map = {
            'customer': 'customers',
            'customers': 'customers',
            'user': 'customers',
            'users': 'customers',
            'order': 'orders',
            'orders': 'orders',
            'purchase': 'orders',
            'sale': 'orders',
            'sales': 'orders',
            'product': 'products',
            'products': 'products',
            'item': 'products',
            'items': 'order_items',
            'category': 'categories',
            'categories': 'categories',
            'revenue': 'total_amount',
            'total': 'total_amount',
            'amount': 'total_amount',
            'price': 'price',
            'quantity': 'quantity',
            'date': 'order_date'
        }
        
        for key, value in entity_map.items():
            if key in query:
                entities.append(value)
        
        return list(set(entities))  # Remove duplicates
    
    def _extract_filters(self, query: str) -> Dict[str, Any]:
        """Extract filter conditions from query"""
        filters = {}
        
        # Time-based filters
        if 'last' in query:
            time_match = re.search(r'last (\d+) (day|week|month|year)s?', query)
            if time_match:
                filters['time_range'] = {
                    'value': int(time_match.group(1)),
                    'unit': time_match.group(2)
                }
        
        # Status filters
        if 'completed' in query or 'complete' in query:
            filters['status'] = 'completed'
        elif 'pending' in query:
            filters['status'] = 'pending'
        elif 'cancelled' in query or 'canceled' in query:
            filters['status'] = 'cancelled'
        
        # Ranking filters
        top_match = re.search(r'top (\d+)', query)
        if top_match:
            filters['limit'] = int(top_match.group(1))
        
        # Category filters
        category_match = re.search(r'category ["\']?(\w+)["\']?', query)
        if category_match:
            filters['category'] = category_match.group(1)
        
        return filters
    
    def _determine_tables(self, entities: List[str], query: str) -> List[str]:
        """Determine which tables are needed for the query"""
        tables = set()
        available_tables = self.schema_reader.get_tables()
        
        # Add tables directly mentioned in entities
        for entity in entities:
            if entity in available_tables:
                tables.add(entity)
        
        # Add related tables based on query context
        if 'per' in query or 'by' in query or 'grouped' in query:
            # Likely need JOIN
            if 'orders' in tables or 'order' in query:
                tables.add('orders')
                if 'customer' in query or 'customers' in entities:
                    tables.add('customers')
                if 'product' in query or 'item' in query:
                    tables.add('order_items')
                    tables.add('products')
        
        # If sales/revenue mentioned, need orders
        if any(word in query for word in ['sales', 'revenue', 'total', 'amount']):
            tables.add('orders')
        
        # Default to orders if no specific table identified
        if not tables:
            tables.add('orders')
        
        return list(tables)


# Singleton instance
query_understanding_agent = QueryUnderstandingAgent()
