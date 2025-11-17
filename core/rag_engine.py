"""
RAGFIN1 Core RAG Engine
Main intelligence layer for financial remittance queries
"""

import os
import json
from typing import List, Dict, Optional, Any
from datetime import datetime
import anthropic
try:
    from pinecone import Pinecone
    PINECONE_AVAILABLE = True
except:
    PINECONE_AVAILABLE = False

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    PSYCOPG2_AVAILABLE = True
except:
    PSYCOPG2_AVAILABLE = False

try:
    import redis
    REDIS_AVAILABLE = True
except:
    REDIS_AVAILABLE = False


class RAGFin1Engine:
    """
    Core RAG engine for RAGFIN1
    Handles query processing, context retrieval, and response generation
    """
    
    def __init__(
        self,
        anthropic_api_key: Optional[str] = None,
        pinecone_api_key: Optional[str] = None,
        database_url: Optional[str] = None,
        redis_url: Optional[str] = None,
        test_mode: bool = False
    ):
        """Initialize RAGFIN1 engine with all required connections"""
        
        self.test_mode = test_mode
        
        # Anthropic Claude client
        api_key_to_use = anthropic_api_key or os.getenv('ANTHROPIC_API_KEY')
        print(f"DEBUG: Using API key: {api_key_to_use[:20]}..." if api_key_to_use else "DEBUG: NO API KEY")
        self.claude = anthropic.Anthropic(
            api_key=api_key_to_use
        )
        self.model = "claude-sonnet-4-20250514"
        
        # Pinecone vector database (optional)
        self.index = None
        if not test_mode and PINECONE_AVAILABLE:
            pinecone_key = pinecone_api_key or os.getenv('PINECONE_API_KEY')
            if pinecone_key:
                try:
                    pc = Pinecone(api_key=pinecone_key)
                    self.index = pc.Index("ragfin1-vectors")
                    print("✅ Pinecone connected")
                except Exception as e:
                    print(f"⚠️  Pinecone not available: {e}")
            else:
                print("ℹ️  Pinecone API key not provided - running without vector search")
        
        # PostgreSQL connection (optional)
        self.db_conn = None
        if not test_mode and PSYCOPG2_AVAILABLE:
            db_url = database_url or os.getenv('DATABASE_URL')
            if db_url:
                try:
                    self.db_conn = psycopg2.connect(db_url)
                    print("✅ PostgreSQL connected")
                except Exception as e:
                    print(f"⚠️  PostgreSQL not available: {e}")
            else:
                print("ℹ️  Database URL not provided - running without database")
        
        # Redis cache (optional)
        self.redis = None
        if not test_mode and REDIS_AVAILABLE:
            redis_url_val = redis_url or os.getenv('REDIS_URL', 'redis://localhost:6379')
            try:
                self.redis = redis.from_url(redis_url_val)
                self.redis.ping()
                print("✅ Redis connected")
            except Exception as e:
                print(f"⚠️  Redis not available: {e}")
                self.redis = None
    
    
    def process_query(
        self,
        query: str,
        context: Optional[Dict] = None,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Main query processing pipeline
        
        Args:
            query: User's question
            context: Additional context (origin, destination, amount, etc)
            user_id: User identifier for logging
            
        Returns:
            Dictionary with answer, sources, and metadata
        """
        
        start_time = datetime.now()
        context = context or {}
        
        # Step 1: Analyze query intent
        intent = self._analyze_intent(query, context)
        
        # Step 2: Retrieve relevant context
        retrieved_context = self._retrieve_context(query, intent, context)
        
        # Step 3: Generate response with Claude
        response = self._generate_response(query, retrieved_context, intent)
        
        # Step 4: Enhance response with calculations/formatting
        final_response = self._enhance_response(response, intent, context)
        
        # Step 5: Log query
        elapsed = (datetime.now() - start_time).total_seconds()
        self._log_query(user_id, query, intent, elapsed, final_response)
        
        return final_response
    
    
    def _analyze_intent(self, query: str, context: Dict) -> str:
        """
        Analyze query to determine intent type
        
        Returns one of:
        - 'comparison': Compare providers
        - 'calculation': Calculate costs
        - 'info': General information
        - 'regulatory': Regulatory/compliance questions
        - 'recommendation': Ask for best option
        """
        
        query_lower = query.lower()
        
        # Keywords for each intent
        comparison_keywords = ['compare', 'mejor', 'best', 'cheapest', 'fastest', 'vs', 'versus']
        calculation_keywords = ['cuanto', 'how much', 'cost', 'fee', 'price', 'calculate']
        regulatory_keywords = ['regulation', 'legal', 'compliance', 'law', 'regulación', 'legal']
        recommendation_keywords = ['recommend', 'should i', 'which', 'recomienda', 'cuál']
        
        if any(kw in query_lower for kw in comparison_keywords):
            return 'comparison'
        elif any(kw in query_lower for kw in calculation_keywords):
            return 'calculation'
        elif any(kw in query_lower for kw in regulatory_keywords):
            return 'regulatory'
        elif any(kw in query_lower for kw in recommendation_keywords):
            return 'recommendation'
        else:
            return 'info'
    
    
    def _retrieve_context(
        self,
        query: str,
        intent: str,
        context: Dict
    ) -> Dict[str, Any]:
        """
        Retrieve relevant context from all sources
        
        Returns:
            Dictionary with vector_results, structured_data, and real_time_data
        """
        
        result = {
            'vector_results': [],
            'structured_data': {},
            'real_time_data': {}
        }
        
        # Vector search for general info and regulatory
        if intent in ['info', 'regulatory']:
            result['vector_results'] = self._vector_search(query, top_k=5)
        
        # Structured data for comparisons and calculations
        if intent in ['comparison', 'calculation', 'recommendation']:
            origin = context.get('origin') or self._extract_country(query, 'from')
            destination = context.get('destination') or self._extract_country(query, 'to')
            
            if origin and destination:
                result['structured_data'] = {
                    'providers': self._get_providers_for_corridor(origin, destination),
                    'corridor_stats': self._get_corridor_stats(origin, destination),
                    'fees': self._get_current_fees(origin, destination)
                }
        
        # Real-time exchange rates
        if intent in ['comparison', 'calculation', 'recommendation']:
            from_curr = context.get('from_currency') or 'USD'
            to_curr = context.get('to_currency') or self._get_currency_for_country(
                context.get('destination')
            )
            if to_curr:
                result['real_time_data']['exchange_rate'] = self._get_exchange_rate(
                    from_curr,
                    to_curr
                )
        
        return result
    
    
    def _vector_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        Search Pinecone vector database
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of relevant documents with metadata
        """
        
        if self.test_mode or not self.index:
            # Return mock data in test mode or when Pinecone unavailable
            return [
                {
                    'text': 'Sample document about remittances',
                    'metadata': {'source': 'test', 'score': 0.95}
                }
            ]
        
        try:
            # TODO: Generate embedding for query
            # For now, return empty
            # In production, use sentence-transformers or OpenAI embeddings
            return []
        except Exception as e:
            print(f"Vector search error: {e}")
            return []
    
    
    def _get_providers_for_corridor(
        self,
        origin: str,
        destination: str,
        amount: float = 500.0
    ) -> List[Dict]:
        """Get providers for a corridor from database"""
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from ragfin1_db import RAGFIN1Database
        
        try:
            db = RAGFIN1Database()
            providers = db.compare_providers(origin, destination, amount)
            db.close()
            return providers if providers else []
        except Exception as e:
            print(f"Error getting providers: {e}")
            return []
        
        try:
            with self.db_conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT p.name, p.rating, p.provider_type, p.website
                    FROM providers p
                    WHERE 
                        %s = ANY(p.supported_countries) AND
                        %s = ANY(p.supported_countries) AND
                        p.is_active = TRUE
                    ORDER BY p.rating DESC
                    LIMIT 20
                """, (origin, destination))
                
                return cur.fetchall()
        except Exception as e:
            print(f"Database error: {e}")
            return []
    
    
    def _get_corridor_stats(self, origin: str, destination: str) -> Dict:
        """Get statistics for a remittance corridor"""
        
        if self.test_mode or not self.db_conn:
            return {
                'annual_volume_usd': 63000000000,
                'avg_cost_percentage': 5.2,
                'popular_providers': ['Western Union', 'MoneyGram', 'Wise']
            }
        
        try:
            with self.db_conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT *
                    FROM corridors
                    WHERE origin_country = %s AND destination_country = %s
                """, (origin, destination))
                
                result = cur.fetchone()
                return dict(result) if result else {}
        except Exception as e:
            print(f"Database error: {e}")
            return {}
    
    
    def _get_current_fees(self, origin: str, destination: str) -> List[Dict]:
        """Get current fee structures for corridor"""
        
        if self.test_mode or not self.db_conn:
            return [
                {
                    'provider': 'Wise',
                    'fixed_fee': 0,
                    'percentage_fee': 0.0065,
                    'delivery_time_hours': 48,
                    'exchange_rate_markup': 0
                }
            ]
        
        try:
            with self.db_conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT 
                        p.name as provider,
                        pf.fixed_fee,
                        pf.percentage_fee,
                        pf.exchange_rate_markup,
                        pf.delivery_time_hours,
                        pf.delivery_methods
                    FROM provider_fees pf
                    JOIN providers p ON p.id = pf.provider_id
                    JOIN corridors c ON c.id = pf.corridor_id
                    WHERE c.origin_country = %s AND c.destination_country = %s
                    ORDER BY pf.last_updated DESC
                """, (origin, destination))
                
                return cur.fetchall()
        except Exception as e:
            print(f"Database error: {e}")
            return []
    
    
    def _get_exchange_rate(self, from_curr: str, to_curr: str) -> Optional[float]:
        """Get current exchange rate"""
        
        if self.test_mode:
            return 17.85  # USD to MXN mock
        
        # Check cache first
        if self.redis:
            cache_key = f"rate:{from_curr}:{to_curr}"
            try:
                cached = self.redis.get(cache_key)
                if cached:
                    return float(cached)
            except:
                pass
        
        # Query database
        if self.db_conn:
            try:
                with self.db_conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT rate
                        FROM exchange_rates
                        WHERE 
                            from_currency = %s AND 
                            to_currency = %s
                        ORDER BY timestamp DESC
                        LIMIT 1
                    """, (from_curr, to_curr))
                    
                    result = cur.fetchone()
                    if result:
                        rate = float(result['rate'])
                        # Cache for 1 hour
                        if self.redis:
                            try:
                                self.redis.setex(cache_key, 3600, str(rate))
                            except:
                                pass
                        return rate
            except Exception as e:
                print(f"Database error: {e}")
        
        return None
    
    
    def _generate_response(
        self,
        query: str,
        context: Dict,
        intent: str
    ) -> str:
        """
        Generate response using Claude
        
        Args:
            query: User's question
            context: Retrieved context
            intent: Query intent type
            
        Returns:
            Generated response text
        """
        
        # Build context string
        context_text = self._build_context_text(context, intent)
        
        # Create system prompt
        system_prompt = self._build_system_prompt(intent)
        
        # Generate response
        try:
            message = self.claude.messages.create(
                model=self.model,
                max_tokens=2000,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": f"""Context:
{context_text}

User Question: {query}

Provide a helpful, accurate response based on the context above. Include specific numbers and provider names when available."""
                    }
                ]
            )
            
            return message.content[0].text
            
        except Exception as e:
            print(f"Claude API error: {e}")
            return "I apologize, but I encountered an error processing your request. Please try again."
    
    
    def _build_context_text(self, context: Dict, intent: str) -> str:
        """Build formatted context string for Claude"""
        
        parts = []
        
        # Vector search results
        if context.get('vector_results'):
            parts.append("## Relevant Information:")
            for doc in context['vector_results'][:3]:
                parts.append(f"- {doc.get('text', '')}")
        
        # Structured data
        if context.get('structured_data'):
            data = context['structured_data']
            
            if data.get('providers'):
                parts.append("\n## Available Providers:")
                for p in data['providers'][:10]:
                    parts.append(f"- {p.get('provider', p.get('name', 'Unknown'))} (Rating: {p.get('rating', 'N/A')})")
            
            if data.get('corridor_stats'):
                stats = data['corridor_stats']
                parts.append(f"\n## Corridor Statistics:")
                parts.append(f"- Annual Volume: ${stats.get('annual_volume_usd', 0):,.0f}")
                parts.append(f"- Average Cost: {stats.get('avg_cost_percentage', 0)}%")
            
            if data.get('fees'):
                parts.append("\n## Current Fees:")
                for fee in data['fees'][:5]:
                    parts.append(f"- {fee['provider']}: {fee.get('percentage_fee', 0)*100:.2f}% + ${fee.get('fixed_fee', 0)}")
        
        # Real-time data
        if context.get('real_time_data', {}).get('exchange_rate'):
            rate = context['real_time_data']['exchange_rate']
            parts.append(f"\n## Current Exchange Rate: {rate}")
        
        return "\n".join(parts) if parts else "No specific context available."
    
    
    def _build_system_prompt(self, intent: str) -> str:
        """Build system prompt based on intent"""
        
        base = """You are RAGFIN1, an expert AI assistant specialized in remittance and money transfer services across the Americas and Caribbean.

Your expertise includes:
- Comparing money transfer providers
- Calculating transfer costs and fees
- Explaining regulatory requirements
- Recommending the best options for specific needs

Always provide accurate, helpful information with specific numbers when available.
Be concise but thorough. Use USD for all calculations unless specified otherwise."""
        
        intent_specific = {
            'comparison': "\n\nFor this comparison query, provide a clear side-by-side analysis of the options, highlighting pros and cons.",
            'calculation': "\n\nFor this calculation, show your work step-by-step and provide the final amount the recipient will receive.",
            'regulatory': "\n\nFor regulatory questions, be precise about requirements and cite specific regulations when possible.",
            'recommendation': "\n\nFor recommendations, consider cost, speed, reliability, and user ratings. Explain your reasoning."
        }
        
        return base + intent_specific.get(intent, '')
    
    
    def _enhance_response(
        self,
        response: str,
        intent: str,
        context: Dict
    ) -> Dict[str, Any]:
        """
        Enhance raw response with structured data and metadata
        
        Returns:
            Dictionary with answer, sources, calculations, etc
        """
        
        return {
            'answer': response,
            'intent': intent,
            'sources': self._extract_sources(context),
            'context_used': bool(context),
            'timestamp': datetime.now().isoformat(),
            'confidence': self._calculate_confidence(response, context)
        }
    
    
    def _extract_sources(self, context: Dict) -> List[str]:
        """Extract source names from context"""
        sources = []
        
        if context.get('vector_results'):
            sources.append('knowledge_base')
        
        if context.get('structured_data', {}).get('providers'):
            sources.append('provider_database')
        
        if context.get('real_time_data', {}).get('exchange_rate'):
            sources.append('exchange_rates')
        
        return sources or ['general_knowledge']
    
    
    def _calculate_confidence(self, response: str, context: Dict) -> float:
        """Calculate confidence score for response"""
        
        # Simple heuristic for now
        score = 0.7  # Base score
        
        if context.get('structured_data'):
            score += 0.15
        
        if context.get('real_time_data'):
            score += 0.10
        
        if len(response) > 100:
            score += 0.05
        
        return min(score, 1.0)
    
    
    def _extract_country(self, query: str, direction: str) -> Optional[str]:
        """
        Extract country from query text
        
        Args:
            query: Query text
            direction: 'from' or 'to'
            
        Returns:
            Country code or None
        """
        
        # Simple country mapping (expand in production)
        countries = {
            'usa': 'USA', 'united states': 'USA', 'us': 'USA', 'estados unidos': 'USA',
            'mexico': 'MEX', 'méxico': 'MEX', 'mx': 'MEX',
            'colombia': 'COL', 'co': 'COL',
            'brazil': 'BRA', 'brasil': 'BRA', 'br': 'BRA',
            'argentina': 'ARG', 'ar': 'ARG',
            'chile': 'CHL', 'cl': 'CHL',
            'peru': 'PER', 'perú': 'PER', 'pe': 'PER',
        }
        
        query_lower = query.lower()
        
        for name, code in countries.items():
            if name in query_lower:
                return code
        
        return None
    
    
    def _get_currency_for_country(self, country_code: Optional[str]) -> Optional[str]:
        """Get currency code for country"""
        
        currency_map = {
            'USA': 'USD',
            'MEX': 'MXN',
            'COL': 'COP',
            'BRA': 'BRL',
            'ARG': 'ARS',
            'CHL': 'CLP',
            'PER': 'PEN',
        }
        
        return currency_map.get(country_code)
    
    
    def _log_query(
        self,
        user_id: Optional[str],
        query: str,
        intent: str,
        elapsed: float,
        response: Dict
    ):
        """Log query for analytics"""
        
        if self.test_mode or not self.db_conn:
            return
        
        try:
            with self.db_conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO query_log 
                    (user_id, query_text, query_type, response_time_ms, timestamp)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    user_id,
                    query,
                    intent,
                    int(elapsed * 1000),
                    datetime.now()
                ))
                self.db_conn.commit()
        except Exception as e:
            print(f"Logging error: {e}")
    
    
    def compare_providers(
        self,
        amount: float,
        from_country: str,
        to_country: str,
        providers: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Compare multiple providers for a specific transfer
        
        Args:
            amount: Amount to send
            from_country: Origin country code
            to_country: Destination country code
            providers: Optional list of provider names to compare
            
        Returns:
            Comparison data with best options
        """
        
        # Get providers and fees
        all_providers = self._get_providers_for_corridor(from_country, to_country)
        fees_data = self._get_current_fees(from_country, to_country)
        exchange_rate = self._get_exchange_rate(
            self._get_currency_for_country(from_country),
            self._get_currency_for_country(to_country)
        )
        
        # Filter if specific providers requested
        if providers:
            providers_lower = [p.lower() for p in providers]
            all_providers = [
                p for p in all_providers 
                if p.get('provider', p.get('name', 'Unknown')).lower() in providers_lower
            ]
            fees_data = [
                f for f in fees_data 
                if f['provider'].lower() in providers_lower
            ]
        
        # Calculate costs for each provider
        comparisons = []
        for fee in fees_data:
            total_fee = fee['fixed_fee'] + (amount * fee['percentage_fee'])
            amount_after_fee = amount - total_fee
            
            # Apply exchange rate
            if exchange_rate:
                recipient_amount = amount_after_fee * exchange_rate * (1 - fee.get('exchange_rate_markup', 0))
            else:
                recipient_amount = amount_after_fee
            
            comparisons.append({
                'provider': fee['provider'],
                'fees': {
                    'fixed': fee['fixed_fee'],
                    'percentage': fee['percentage_fee'] * 100,
                    'total': total_fee
                },
                'exchange_rate': exchange_rate,
                'recipient_receives': round(recipient_amount, 2),
                'delivery_time': f"{fee['delivery_time_hours']//24} days" if fee['delivery_time_hours'] >= 24 else f"{fee['delivery_time_hours']} hours",
                'delivery_methods': fee.get('delivery_methods', []),
                'rating': next((p['rating'] for p in all_providers if p.get('provider', p.get('name', 'Unknown')) == fee['provider']), None)
            })
        
        # Sort by recipient receives (best first)
        comparisons.sort(key=lambda x: x['recipient_receives'], reverse=True)
        
        # Determine best for different criteria
        best_for = {}
        if comparisons:
            best_for['lowest_cost'] = comparisons[0]['provider']
            fastest = min(comparisons, key=lambda x: int(x['delivery_time'].split()[0]))
            best_for['fastest'] = fastest['provider']
            highest_rated = max(comparisons, key=lambda x: x['rating'] or 0)
            best_for['highest_rated'] = highest_rated['provider']
        
        return {
            'comparisons': comparisons,
            'best_for': best_for,
            'amount_sent': amount,
            'corridor': f"{from_country} → {to_country}"
        }
    
    
    def close(self):
        """Close all connections"""
        if hasattr(self, 'db_conn') and self.db_conn:
            self.db_conn.close()
        if hasattr(self, 'redis') and self.redis:
            self.redis.close()


# Example usage
if __name__ == "__main__":
    # Initialize engine
    engine = RAGFin1Engine(test_mode=True)
    
    # Test query
    result = engine.process_query(
        query="What's the cheapest way to send $500 to Mexico?",
        context={'origin': 'USA', 'destination': 'MEX'}
    )
    
    print(json.dumps(result, indent=2))
    
    # Test comparison
    comparison = engine.compare_providers(
        amount=1000,
        from_country='USA',
        to_country='MEX'
    )
    
    print(json.dumps(comparison, indent=2))




