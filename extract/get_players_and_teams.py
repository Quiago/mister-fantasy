#!/usr/bin/env python3
import argparse
import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import aiofiles
import aiohttp
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskID,
    TextColumn,
    TimeElapsedColumn,
)

# --- Constantes de Configuración ---
# Mueve las cookies y headers fuera de la lógica principal para mayor claridad.
_API_URL = "https://mister.mundodeportivo.com/ajax/sw/players"
_COOKIES = {
    'PHPSESSID': '44ca9caaf4a2d77f365c6e614af8861d',
    'token': 'eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiIxNzU4MjI5MTcxIiwidXNlcmlkIjoiMTM2NzM3OSIsImFsZyI6IkVTMjU2In0.GCdONQZ-pwxM_-Mq1A6lg2ElRdBGLEZ17HUO5eT3744vLpLRYB_t3iG-WwZSH9CRNYPb-VoOFTxksVQwQ1rC3Q',
    'refresh-token': 'eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiI0OTEzOTAyNDcxIiwicmVmcmVzaCI6Im1QZ0pQVzNtWGJFcHp0UjY5U0VNcyIsImlkX3Rva2VuX2xpZmV0aW1lX2luX21pbiI6IjUiLCJhbGciOiJFUzI1NiJ9.5jRYvFYcNLV3olzwrkN-WmPpPWsthh5Am8i1XFWhBXoYyk_d4sYDlyQZQINKesfW4t9RsWY5quimxNCxMuS7bA',
    "authenticated": "true",
}
_HEADERS = {
    'accept': '*/*',
    'accept-language': 'en-US,en;q=0.9,es;q=0.8',
    'content-type': 'application/x-www-form-urlencoded; charset=UTF-8',
    'origin': 'https://mister.mundodeportivo.com',
    'priority': 'u=1, i',
    'referer': 'https://mister.mundodeportivo.com/market',
    'sec-ch-ua': '"Not)A;Brand";v="8", "Chromium";v="138"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Linux"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36',
    'x-auth': '4b2bb8823ddc103cc8c98beb5d936c48',
    'x-requested-with': 'XMLHttpRequest',
}


class MisterFantasyScraper:
    """
    Una clase para scrapear datos de jugadores de Mister Fantasy de forma asíncrona usando offset.

    Utiliza aiohttp para las peticiones, rich para la salida en consola y sigue
    buenas prácticas de OOP y logging.
    """

    def __init__(
        self,
        output_dir: str,
        max_concurrent: int,
        console: Console,
    ):
        self.output_dir = Path(output_dir)
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.console = console
        self.session: Optional[aiohttp.ClientSession] = None
        self.logger = logging.getLogger(__name__)
        self.start_time = time.time()
        self.stats = {"success": 0, "not_found": 0, "failed": 0}

    async def __aenter__(self):
        """Inicializa la sesión aiohttp al entrar en el contexto."""
        connector = aiohttp.TCPConnector(limit_per_host=20, ssl=False)
        timeout = aiohttp.ClientTimeout(total=20)
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            cookies=_COOKIES,
            headers=_HEADERS,
        )
        self.logger.info("ClientSession inicializada.")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cierra la sesión aiohttp al salir del contexto."""
        if self.session:
            await self.session.close()
            self.logger.info("ClientSession cerrada.")

    async def fetch_players_by_offset(self, offset: int) -> Optional[Dict[str, Any]]:
        """Obtiene un lote de jugadores de la API usando un offset."""
        payload = {"post": "players", "offset": str(offset)}
        async with self.semaphore:
            try:
                self.logger.debug(f"Fetching players with offset: {offset}")
                async with self.session.post(_API_URL, data=payload) as response:
                    response.raise_for_status()
                    data = await response.json()

                    # La API puede devolver una lista vacía en 'players' cuando no hay más datos
                    if not data or not data.get("data") or not data["data"].get("players"):
                        self.logger.info(f"No more players found at offset {offset}. Stopping.")
                        self.stats["not_found"] += 1
                        return None

                    return data

            except aiohttp.ClientError as e:
                self.logger.error(f"Network error fetching offset {offset}: {e}")
                self.stats["failed"] += 1
                return None
            except json.JSONDecodeError:
                self.logger.error(f"Failed to decode JSON for offset {offset}")
                self.stats["failed"] += 1
                return None
            except Exception as e:
                self.logger.exception(f"Unexpected error fetching offset {offset}: {e}")
                self.stats["failed"] += 1
                return None

    async def save_player_data(self, offset: int, data: Dict[str, Any]):
        """Guarda los datos de un lote de jugadores en un archivo JSON."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        file_path = self.output_dir / f"players_{offset}.json"
        
        try:
            async with aiofiles.open(file_path, "w", encoding="utf-8") as f:
                # Guardamos la respuesta completa que contiene el lote de jugadores
                await f.write(json.dumps(data, indent=4, ensure_ascii=False))
            
            num_players = len(data.get("data", {}).get("players", []))
            self.logger.info(f"Saved {num_players} players from offset {offset} to {file_path}")
            self.stats["success"] += 1
        except Exception as e:
            self.logger.exception(f"Failed to write file for offset {offset}: {e}")
            self.stats["failed"] += 1

    async def worker(self, offset: int, progress: Progress, task_id: TaskID) -> bool:
        """
        Tarea de trabajo que obtiene y guarda los datos de un lote de jugadores.
        Devuelve True si tiene éxito, False si falla o no encuentra datos.
        """
        # IMPORTANTE: Usar asyncio.sleep en lugar de time.sleep para no bloquear
        await asyncio.sleep(1.5) 
        
        player_data = await self.fetch_players_by_offset(offset)
        
        if player_data:
            await self.save_player_data(offset, player_data)
            # Actualiza la barra de progreso con el número de jugadores encontrados
            num_players = len(player_data.get("data", {}).get("players", []))
            progress.update(task_id, advance=num_players)
            return True
        
        progress.update(task_id, advance=0) # No avanza si falla
        return False

    async def run(self):
        """Orquesta el proceso completo de scraping usando un bucle while."""
        current_offset = 0
        
        # El total es desconocido, por lo que la barra de progreso será indeterminada al principio.
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            "•",
            TextColumn("{task.completed} players found"),
            "•",
            TimeElapsedColumn(),
            console=self.console,
        ) as progress:
            task_id = progress.add_task("[green]Scraping players...", total=None)
            
            while True:
                # Crea un lote de tareas para ejecutar en paralelo
                offsets_to_run = [current_offset + i * 50 for i in range(self.max_concurrent)]
                tasks = [self.worker(off, progress, task_id) for off in offsets_to_run]
                
                self.console.print(f"Running batch with offsets starting from {current_offset}...")
                results = await asyncio.gather(*tasks)

                # Si CUALQUIER tarea en el lote falla (devuelve False), detiene el scraping.
                if not all(results):
                    self.console.print(
                        "\n[yellow]Stopping scraper: An empty or failed response was received.[/yellow]"
                    )
                    break
                
                # Prepara el siguiente lote de offsets
                current_offset += self.max_concurrent * 50

        # Imprimir resumen final
        elapsed_time = time.time() - self.start_time
        total_processed = sum(self.stats.values())
        self.console.print("\n[bold green]✓ Scraping completado![/bold green]")
        self.console.print(f"[cyan]• Total de peticiones de offset procesadas:[/cyan] {total_processed}")
        self.console.print(f"[green]  - Lotes exitosos:[/green] {self.stats['success']}")
        self.console.print(f"[yellow]  - Lotes no encontrados/vacíos:[/yellow] {self.stats['not_found']}")
        self.console.print(f"[red]  - Lotes fallidos:[/red] {self.stats['failed']}")
        self.console.print(f"[cyan]• Tiempo total:[/cyan] {elapsed_time:.2f} segundos")
        if elapsed_time > 0 and total_processed > 0:
            speed = total_processed / elapsed_time
            self.console.print(f"[cyan]• Velocidad media:[/cyan] {speed:.1f} lotes/segundo")


def setup_logging(log_level: str = "INFO", verbose: bool = False):
    """Configura el logging para guardar en archivo y mostrar en consola con rich."""
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"scraper_{int(time.time())}.log"

    handlers: List[logging.Handler] = [logging.FileHandler(log_file, encoding="utf-8")]
    if verbose:
        handlers.append(RichHandler(console=Console(), show_time=False, show_path=False))
    
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )

    logging.getLogger("aiohttp").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    
    return log_file


async def main():
    parser = argparse.ArgumentParser(description="Scraper asíncrono para datos de jugadores de Mister Fantasy por offset.")
    parser.add_argument("-o", "--output", default="players_data_offset_LaLiga", help="Directorio de salida.")
    parser.add_argument("--max-concurrent", type=int, default=10, help="Máximo de peticiones concurrentes.")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO", help="Nivel de logging.")
    parser.add_argument("--verbose", action="store_true", help="Muestra logs detallados en consola.")

    args = parser.parse_args()
    console = Console()
    
    log_file = setup_logging(log_level=args.log_level, verbose=args.verbose)

    console.print("[bold blue]🕷️  Mister Fantasy Scraper (Offset Mode) 🕷️[/bold blue]")
    console.print(f"[cyan]📁 Directorio de salida:[/cyan] {args.output}")
    console.print(f"[cyan]📋 Archivo de log:[/cyan] {log_file}")
    console.print(f"[cyan]⚡ Peticiones concurrentes:[/cyan] {args.max_concurrent}")
    console.print()

    async with MisterFantasyScraper(
        output_dir=args.output,
        max_concurrent=args.max_concurrent,
        console=console,
    ) as scraper:
        await scraper.run()


if __name__ == "__main__":
    asyncio.run(main())

