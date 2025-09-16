import unittest
import time
from unittest.mock import patch, MagicMock

from app.circuit_breaker import CircuitBreaker, CircuitState, CircuitBreakerRegistry, create_circuit_breaker_middleware


class TestCircuitBreaker(unittest.TestCase):
    def setUp(self):
        self.breaker = CircuitBreaker(failure_threshold=2, window_seconds=60, open_seconds=5)

    def test_initial_state(self):
        """Vérifie que l'état initial est CLOSED"""
        self.assertTrue(self.breaker.allow_request("test_service"))
        # Vérifier que l'état est CLOSED
        self.assertEqual(self.breaker._state["test_service"][0], CircuitState.CLOSED)

    def test_failure_threshold(self):
        """Vérifie que le circuit s'ouvre après avoir atteint le seuil d'échecs"""
        # Rapporter deux échecs
        self.breaker.report_failure("test_service")
        self.breaker.report_failure("test_service")
        
        # Vérifier que le circuit est ouvert
        self.assertFalse(self.breaker.allow_request("test_service"))
        self.assertEqual(self.breaker._state["test_service"][0], CircuitState.OPEN)

    def test_reset_after_open_seconds(self):
        """Vérifie que le circuit passe à HALF_OPEN après open_seconds"""
        # Ouvrir le circuit
        self.breaker.report_failure("test_service")
        self.breaker.report_failure("test_service")
        self.assertFalse(self.breaker.allow_request("test_service"))
        
        # Simuler le passage du temps
        with patch.object(time, 'time', return_value=time.time() + 6):
            # Vérifier que le circuit est en HALF_OPEN
            self.assertTrue(self.breaker.allow_request("test_service"))
            self.assertEqual(self.breaker._state["test_service"][0], CircuitState.HALF_OPEN)

    def test_success_in_half_open(self):
        """Vérifie que le circuit se ferme après un succès en HALF_OPEN"""
        # Ouvrir le circuit puis passer à HALF_OPEN
        self.breaker.report_failure("test_service")
        self.breaker.report_failure("test_service")
        with patch.object(time, 'time', return_value=time.time() + 6):
            self.assertTrue(self.breaker.allow_request("test_service"))
            
            # Rapporter un succès
            self.breaker.report_success("test_service")
            
            # Vérifier que le circuit est fermé
            self.assertEqual(self.breaker._state["test_service"][0], CircuitState.CLOSED)

    def test_failure_in_half_open(self):
        """Vérifie que le circuit s'ouvre à nouveau après un échec en HALF_OPEN"""
        # Ouvrir le circuit puis passer à HALF_OPEN
        self.breaker.report_failure("test_service")
        self.breaker.report_failure("test_service")
        with patch.object(time, 'time', return_value=time.time() + 6):
            self.assertTrue(self.breaker.allow_request("test_service"))
            
            # Rapporter un échec
            self.breaker.report_failure("test_service")
            
            # Vérifier que le circuit est ouvert
            self.assertEqual(self.breaker._state["test_service"][0], CircuitState.OPEN)


class TestCircuitBreakerRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = CircuitBreakerRegistry()

    def test_get_breaker(self):
        """Vérifie que get_breaker crée ou récupère un circuit breaker"""
        # Obtenir un nouveau breaker
        breaker1 = self.registry.get_breaker("test_service", 2, 60, 5)
        self.assertIsInstance(breaker1, CircuitBreaker)
        
        # Obtenir le même breaker
        breaker2 = self.registry.get_breaker("test_service", 2, 60, 5)
        self.assertIs(breaker1, breaker2)

    def test_different_services(self):
        """Vérifie que des services différents ont des breakers différents"""
        breaker1 = self.registry.get_breaker("service1", 2, 60, 5)
        breaker2 = self.registry.get_breaker("service2", 2, 60, 5)
        self.assertIsNot(breaker1, breaker2)


class TestCircuitBreakerMiddleware(unittest.TestCase):
    def setUp(self):
        self.registry = CircuitBreakerRegistry()
        self.middleware = create_circuit_breaker_middleware("test_service", 2, 60, 5, self.registry)

    @patch('app.circuit_breaker.CircuitBreaker.allow_request')
    async def test_middleware_allow_request(self, mock_allow_request):
        """Vérifie que le middleware appelle allow_request"""
        mock_allow_request.return_value = True
        
        # Créer une requête et une réponse mock
        request = MagicMock()
        call_next = MagicMock()
        call_next.return_value = MagicMock()
        
        # Appeler le middleware
        await self.middleware(request, call_next)
        
        # Vérifier que allow_request a été appelé
        mock_allow_request.assert_called_once_with("test_service")

    @patch('app.circuit_breaker.CircuitBreaker.allow_request')
    async def test_middleware_circuit_open(self, mock_allow_request):
        """Vérifie que le middleware retourne une erreur 503 quand le circuit est ouvert"""
        mock_allow_request.return_value = False
        
        # Créer une requête mock
        request = MagicMock()
        call_next = MagicMock()
        
        # Appeler le middleware
        response = await self.middleware(request, call_next)
        
        # Vérifier que la réponse est 503
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.content, b'{"detail":"Service temporarily unavailable"}')


if __name__ == '__main__':
    unittest.main()