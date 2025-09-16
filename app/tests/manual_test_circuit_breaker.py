import asyncio
import httpx
import time
from rich.console import Console
from rich.table import Table

# Configuration
API_GATEWAY_URL = "http://localhost:8000"
TEST_SERVICE = "document-service"
TEST_ENDPOINT = f"/api/{TEST_SERVICE}/documents"

console = Console()

async def test_circuit_breaker():
    """Test manuel du circuit breaker"""
    console.print("[bold green]Test manuel du Circuit Breaker[/bold green]")
    console.print(f"URL: {API_GATEWAY_URL}{TEST_ENDPOINT}")
    console.print("\nCe test va simuler des échecs pour déclencher le circuit breaker.")
    console.print("Assurez-vous que l'API Gateway est en cours d'exécution mais que le service cible est arrêté.\n")
    
    # Créer un client HTTP
    async with httpx.AsyncClient(timeout=5.0) as client:
        # Tableau pour afficher les résultats
        table = Table(title="Résultats des requêtes")
        table.add_column("#", justify="right")
        table.add_column("Statut")
        table.add_column("Temps (ms)")
        table.add_column("Message")
        
        # Effectuer plusieurs requêtes pour déclencher le circuit breaker
        for i in range(1, 11):
            start_time = time.time()
            try:
                response = await client.get(f"{API_GATEWAY_URL}{TEST_ENDPOINT}")
                elapsed = int((time.time() - start_time) * 1000)
                
                if response.status_code == 503 and "Service temporarily unavailable" in response.text:
                    table.add_row(
                        str(i),
                        f"[bold red]{response.status_code}[/bold red]",
                        f"{elapsed}",
                        "[yellow]Circuit ouvert[/yellow]"
                    )
                else:
                    table.add_row(
                        str(i),
                        f"[bold red]{response.status_code}[/bold red]",
                        f"{elapsed}",
                        f"Échec normal: {response.text[:50]}..."
                    )
            except httpx.RequestError as e:
                elapsed = int((time.time() - start_time) * 1000)
                table.add_row(
                    str(i),
                    "[bold red]ERR[/bold red]",
                    f"{elapsed}",
                    f"Erreur: {str(e)[:50]}..."
                )
            
            # Pause entre les requêtes
            await asyncio.sleep(1)
        
        console.print(table)
        
        # Attendre que le circuit se réinitialise
        console.print("\n[bold yellow]Attente de 6 secondes pour que le circuit passe en HALF_OPEN...[/bold yellow]")
        await asyncio.sleep(6)
        
        # Tester la réinitialisation
        console.print("\n[bold green]Test de la réinitialisation du circuit (HALF_OPEN)[/bold green]")
        table = Table(title="Test de réinitialisation")
        table.add_column("#", justify="right")
        table.add_column("Statut")
        table.add_column("Temps (ms)")
        table.add_column("Message")
        
        start_time = time.time()
        try:
            response = await client.get(f"{API_GATEWAY_URL}{TEST_ENDPOINT}")
            elapsed = int((time.time() - start_time) * 1000)
            
            if response.status_code == 503 and "Service temporarily unavailable" in response.text:
                table.add_row(
                    "1",
                    f"[bold red]{response.status_code}[/bold red]",
                    f"{elapsed}",
                    "[yellow]Circuit toujours ouvert[/yellow]"
                )
            else:
                table.add_row(
                    "1",
                    f"[bold red]{response.status_code}[/bold red]",
                    f"{elapsed}",
                    f"Circuit en HALF_OPEN: {response.text[:50]}..."
                )
        except httpx.RequestError as e:
            elapsed = int((time.time() - start_time) * 1000)
            table.add_row(
                "1",
                "[bold red]ERR[/bold red]",
                f"{elapsed}",
                f"Erreur: {str(e)[:50]}..."
            )
        
        console.print(table)
        
        # Vérifier les métriques Prometheus
        console.print("\n[bold green]Vérification des métriques Prometheus[/bold green]")
        try:
            response = await client.get(f"{API_GATEWAY_URL}/metrics")
            if response.status_code == 200:
                metrics = response.text
                circuit_breaker_metrics = [line for line in metrics.split('\n') if 'circuit_breaker' in line]
                
                if circuit_breaker_metrics:
                    console.print("[green]Métriques du circuit breaker trouvées:[/green]")
                    for line in circuit_breaker_metrics:
                        console.print(f"  {line}")
                else:
                    console.print("[red]Aucune métrique de circuit breaker trouvée[/red]")
            else:
                console.print(f"[red]Erreur lors de la récupération des métriques: {response.status_code}[/red]")
        except httpx.RequestError as e:
            console.print(f"[red]Erreur lors de la récupération des métriques: {str(e)}[/red]")


if __name__ == "__main__":
    asyncio.run(test_circuit_breaker())