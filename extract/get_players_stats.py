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
import pandas as pd
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskID,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

# --- Constantes de Configuración ---
# Mueve las cookies y headers fuera de la lógica principal para mayor claridad.
_API_URL = "https://mister.mundodeportivo.com/ajax/sw/players"
_COOKIES = {
    "PHPSESSID": "44ca9caaf4a2d77f365c6e614af8861d",
    "referer": "https%3A%2F%2Fwww.google.com%2F",
    "token": "eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiIxNzU4MjgyNzY3IiwidXNlcmlkIjoiMTM2NzM3OSIsImFsZyI6IkVTMjU2In0.7cJsNPZgVvE5DNDP0_SuEQ8n8eU6IRWGY1NQyd3F-PAO8cRsm5uJDjIoLdCnuf4zSkTPXxC6LwrRFhWYjVUgAg",
    "refresh-token": "eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiI0OTEzOTU2MDY3IiwicmVmcmVzaCI6Im1QZ0pQVzNtWGJFcHp0UjY5U0VNcyIsImlkX3Rva2VuX2xpZmV0aW1lX2luX21pbiI6IjUiLCJhbGciOiJFUzI1NiJ9.CSiEkjuMO--7I88YdXiGXmoq6hGm3V8ZcWMKqLR3kWDBTRn0OkjCxjV122aB6DcxsHX40kaM58RXhFgRCiXITQ",
    "authenticated": "true",
}
_HEADERS = {
    "accept": "*/*",
    "accept-language": "en-US,en;q=0.9,es;q=0.8",
    "baggage": "sentry-environment=prod,sentry-public_key=3c0199b62f084526b2eccf27e2eae113,sentry-trace_id=6f7ba5fca007471fb327785816aa2002,sentry-sample_rate=0.05,sentry-sampled=false",
    "content-type": "application/x-www-form-urlencoded; charset=UTF-8",
    "origin": "https://mister.mundodeportivo.com",
    "priority": "u=1, i",
    "referer": "https://mister.mundodeportivo.com/market",
    "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Linux"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "sentry-trace": "6f7ba5fca007471fb327785816aa2002-83c5af7580ad6d9f-0",
    "user-agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
    "x-auth": "4b2bb8823ddc103cc8c98beb5d936c48",
    "x-requested-with": "XMLHttpRequest",
    # 'cookie': 'PHPSESSID=44ca9caaf4a2d77f365c6e614af8861d; referer=https%3A%2F%2Fwww.google.com%2F; didomi_token=eyJ1c2VyX2lkIjoiMTk5NWNmMzctNTI1Zi02YTc2LWIwODktMDMxOTc5M2E4Y2EwIiwiY3JlYXRlZCI6IjIwMjUtMDktMThUMTM6MTE6MjMuMTczWiIsInVwZGF0ZWQiOiIyMDI1LTA5LTE4VDEzOjExOjI0Ljc1OFoiLCJ2ZW5kb3JzIjp7ImVuYWJsZWQiOlsiZ29vZ2xlIiwiYzpwaWFuby1ic1hwclg4dyIsImM6bHVjaWRob2xkLXlmdGJXVGY3IiwiYzpzYWxlc2ZvcmNlLUI0WEI1UU5aIiwiYzpsaXZlZnlyZS00Y2JOV1lFeiIsImM6eW91dHViZS1EV3RqQ1VLYiIsImM6YWNjZW5nYWdlLUVXRUx4MzRnIiwiYzpjaGFydGJlYXQtaHhLaEZiQXciLCJjOmFtYXpvbmFkcy05YzVUTkdhaiIsImM6dHdpdHRlcndpLXdVbUJubkt5IiwiYzpmYWNlYm9va3ctMmthN1Z3UTgiLCJjOmdvb2dsZW9wdC1RaGlBZG1WYSIsImM6Z2djcm9sbHVwLW5OSGVpMmFXIiwiYzpmYWNlYm9va2EtZnJVOU01SlkiLCJjOmdvb2dsZWFuYS1HMmJzRUp5VCIsImM6Z29vZ2xlYXVkLUxEalZZa2VhIiwiYzppbnN0YWdyYW0tdFdtSmdKcHEiLCJjOm5ldHF1ZXN0LU4yblc0ZnBHIiwiYzpwcm9jdGVyYW4tSzROdzh4TUMiLCJjOmNvbXNjb3JlLWpVRmM5aWNZIiwiYzpzcG90aW0tM0ZLSDYyeUMiLCJjOnl1c3AtejhOaTQ0Wk0iLCJjOndlbWFzc21lZC1QR1o2M0Z4WSIsImM6ZXZvbG9rLWl6S3o3QVlWIiwiYzp2aWRlb2xvZ3kiLCJjOmdvb2dsZWZpci1IOGtjaUZKRyIsImM6bGFsaWdhLVk2WVEyMlJSIiwiYzphZHN2aXUtVlQyNm0zUWIiLCJjOm1pY3Jvc29mdCIsImM6aGF2YXNtZWRpLUJBRzdwSkRlIiwiYzpmcmFjdGlvbmFsLW4yallERlBOIl19LCJwdXJwb3NlcyI6eyJlbmFibGVkIjpbImRldmljZV9jaGFyYWN0ZXJpc3RpY3MiLCJnZW9sb2NhdGlvbl9kYXRhIl19LCJ2ZW5kb3JzX2xpIjp7ImVuYWJsZWQiOlsiZ29vZ2xlIl19LCJ2ZXJzaW9uIjoyLCJhYyI6IkRIYUJzQUVZQUxJQVhRQTJBQjZBRXFBTVFBbTRCaWdEUGdIbWdQY0E5NENIQUVsZ00xQWVxQkJzQ0lnRVJ3SWtnUlRBbEVCTFVDZmdGRlFMRGdXcEF4RUJuTURVNEhLQU9uQWRXQTdDQjdFRURBSXpRU0dBbk9CTzhDZ2dGQjRLVWdVNmdyUEJhQUMwWUZzZ0xuUVhrZ3c2QmljREc0R093QUFBLkRIYUJzQUVZQUxJQVhRQTJBQjZBRXFBTVFBbTRCaWdEUGdIbWdQY0E5NENIQUVsZ00xQWVxQkJzQ0lnRVJ3SWtnUlRBbEVCTFVDZmdGRlFMRGdXcEF4RUJuTURVNEhLQU9uQWRXQTdDQjdFRURBSXpRU0dBbk9CTzhDZ2dGQjRLVWdVNmdyUEJhQUMwWUZzZ0xuUVhrZ3c2QmljREc0R093QUFBIn0=; euconsent-v2=CQX8PMAQX8PMAAHABBENB8FsAP_gAEPgAAiQLmtR_G__bWlr-b73aftkeYxP9_hr7sQxBgbJk24FzLvW_JwXx2E5NAzatqIKmRIAu3TBIQNlHJDURVCgKIgVryDMaEyUoTNKJ6BkiFMRI2NYCFxvm4pjeQCY5vr99lc1mB-N7dr82dzyy6hHn3a5_2S1WJCdIYetDfv8ZBKT-9IEd_x8v4v4_F7pE2-eS1n_pGvp6D9-Yns_dBmx9_baffzPn__rl_e7X_vf_n37v943H77v____f_-7_-C5gAJhoVEEZZECIRKBhBAgAUFYQAUCAIAAEgaICAEwYFOQMAF1hMgBACgAGCAEAAIMAAQAACQAIRABQAQCAACAQKAAMACAICAAgYAAwAWIgEAAIDoGKYEEAgWACRmVQaYEoACQQEtlQgkAwIK4QhFngEECImCgAABAAKAgAAeCwEJJASsSCALiCaAAAgAACiBAgRSNmAIKAzRaA8GT6MjTAMHzBMkpkGQBMEZCSbEJvQmHikKIUEOQGxSzAAAA.f_wACHwAAAAA; authenticated=true; sui_1pc=1758201099880A7F122CC3F0EA5BC72963F28BC8441634F08828F3CD; goodbye-ads-seen=1; _gid=GA1.2.521286323.1758201100; _cc_id=c45850bfe85a0ce01a10b7f76cb69774; panoramaId_expiry=1758805901257; panoramaId=5d2539ad7e9aeb6db1d3abcd5a3a4945a702d74d694b3ea0e7034824ed57ce26; panoramaIdType=panoIndiv; connectId={"ttl":86400000,"lastUsed":1758201104453,"lastSynced":1758201104453}; _pubcid=686d9d61-f0a4-4817-8c6e-eae366ee6e11; _pubcid_cst=%2BSyiLOMsiA%3D%3D; pbjs-unifiedid=%7B%22TDID%22%3A%2258a51314-914c-4e79-ab52-5a320dd88c3e%22%2C%22TDID_LOOKUP%22%3A%22TRUE%22%2C%22TDID_CREATED_AT%22%3A%222025-08-18T13%3A12%3A39%22%7D; pbjs-unifiedid_cst=%2BSyiLOMsiA%3D%3D; utm=%7B%22source%22%3A%22User_invite%22%2C%22medium%22%3Anull%2C%22campaign%22%3A%22referral_feed%22%7D; cto_bidid=NAvvyl9JNDZ5emZpMTBDZzJBSkxpM0FJaERBYjhRdmYwZGFwd21OSm90VnZPJTJGT3RiWlRQOUhReUF3V2dCVnNaUlFmYUs4TnM3ckttUlpvSDBQMmtGVEliMnB2RDhwVEVGUEJxVGNoWXlTVnhYa1l3SlBhYWElMkZoY1RsOHlUQmk1RmVzZHc; token=eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiIxNzU4MjgyNzY3IiwidXNlcmlkIjoiMTM2NzM3OSIsImFsZyI6IkVTMjU2In0.7cJsNPZgVvE5DNDP0_SuEQ8n8eU6IRWGY1NQyd3F-PAO8cRsm5uJDjIoLdCnuf4zSkTPXxC6LwrRFhWYjVUgAg; refresh-token=eyJhbGciOiJFUzI1NiJ9.eyJleHAiOiI0OTEzOTU2MDY3IiwicmVmcmVzaCI6Im1QZ0pQVzNtWGJFcHp0UjY5U0VNcyIsImlkX3Rva2VuX2xpZmV0aW1lX2luX21pbiI6IjUiLCJhbGciOiJFUzI1NiJ9.CSiEkjuMO--7I88YdXiGXmoq6hGm3V8ZcWMKqLR3kWDBTRn0OkjCxjV122aB6DcxsHX40kaM58RXhFgRCiXITQ; fg_last_seen=2025-09-19; _dc_gtm_UA-67191387-4=1; ___iat_ses=824DE2000DBD5367; ___iat_vis=824DE2000DBD5367.dd04b3082fb6ee93afc0a2c7d13b7aca.1758282470832.0f1559261bc91c8ae6680dac4a180118.IJROAMJORM.11111111.1-0.dd04b3082fb6ee93afc0a2c7d13b7aca; cto_bundle=skkmpl91elZxNDJvY0lxMXBkbUNQUSUyQjVpU0JpeE5UaWFtdGtXWjZUM3MzNCUyQmdUa0FtQVlBVGxldmslMkYwZkptNGQxVlNiSTBJSk11Z2o1ZVdTaUllZUI5UDlHUzVrVlkzb0xHQ2VkQzV2T2t5Sk4lMkZNaFFuTThVenJMQWklMkZkZFV0U0NaT2FtYjI2c3pBYmk2dmxkZUdaVjNycGl5cFNIJTJCdFE3JTJGa3JLVHlHVnJrZ3dSZyUzRA; FCNEC=%5B%5B%22AKsRol9G7H695UKLXr5BkBcKHbYExvzbv3nFn_V6eM8SSmLaOmbGCYRgWeuAUDc4bJ1uPU7N6LbfP2a060VIGUMrXfY2KO0qftLVo62t_S7qUD0LMBpkCmSckZWyyoXT80SEdWl12O7dTmWtDmU1VIuxIqxf8Yt7_w%3D%3D%22%5D%5D; __gads=ID=7d92ca8922f7986f:T=1758201100:RT=1758282472:S=ALNI_MY1OkwZNyAZyL78sGq3KnGfIsoi_w; __gpi=UID=0000128d85b78649:T=1758201100:RT=1758282472:S=ALNI_MYIFJ3uATfvw4osg8xH8Y_C0JF-SQ; __eoi=ID=0b39c46d8009dfb9:T=1758201100:RT=1758282472:S=AA-AfjbebuIyy7aZOvYPtZMHCUzm; _ga_7PVNCJC9CZ=GS2.1.s1758282468$o6$g1$t1758282481$j60$l0$h0; _ga=GA1.2.187078838.1758201084; _ga_KHXQ0540MR=GS2.1.s1758282469$o6$g1$t1758282482$j59$l0$h0',
}


class MisterFantasyScraper:
    """
    Una clase para scrapear datos de jugadores de Mister Fantasy de forma asíncrona.

    Utiliza aiohttp para las peticiones, rich para la salida en consola y sigue
    buenas prácticas de OOP y logging.
    """

    def __init__(
        self,
        output_dir: str,
        max_concurrent: int,
        console: Console,
        input_dir: str,
    ):
        self.output_dir = Path(output_dir)
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.console = console
        self.session: Optional[aiohttp.ClientSession] = None
        self.logger = logging.getLogger(__name__)
        self.start_time = time.time()
        self.stats = {"success": 0, "not_found": 0, "failed": 0}
        self.player_ids: List[int] = []
        self.input_dir = Path(input_dir)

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

    async def fetch_player(self, player_id: int) -> Optional[Dict[str, Any]]:
        """Obtiene los datos de un único jugador de la API."""
        payload = {"post": "players", "id": str(player_id)}
        async with self.semaphore:
            try:
                self.logger.debug(f"Fetching player ID: {player_id}")
                async with self.session.post(_API_URL, data=payload) as response:
                    response.raise_for_status()
                    data = await response.json()

                    if not data or "data" not in data or not data["data"].get("player"):
                        self.logger.info(f"No player data found for ID {player_id}")
                        self.stats["not_found"] += 1
                        return None

                    return data

            except aiohttp.ClientError as e:
                self.logger.error(f"Network error fetching ID {player_id}: {e}")
                self.stats["failed"] += 1
                return None
            except json.JSONDecodeError:
                self.logger.error(f"Failed to decode JSON for ID {player_id}")
                self.stats["failed"] += 1
                return None
            except Exception as e:
                self.logger.exception(f"Unexpected error fetching ID {player_id}: {e}")
                self.stats["failed"] += 1
                return None

    async def save_player_data(self, player_id: int, data: Dict[str, Any]):
        """Guarda los datos de un jugador en un archivo JSON."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        # Usar el ID del jugador para el nombre de archivo es más seguro y único
        file_path = self.output_dir / f"{player_id}.json"

        try:
            async with aiofiles.open(file_path, "w", encoding="utf-8") as f:
                await f.write(json.dumps(data, indent=4, ensure_ascii=False))
            self.logger.info(f"Saved data for player ID {player_id} to {file_path}")
            self.stats["success"] += 1
        except Exception as e:
            self.logger.exception(
                f"Failed to write file for player ID {player_id}: {e}"
            )
            self.stats["failed"] += 1

    async def worker(self, player_id: int, progress: Progress, task_id: TaskID):
        """Tarea de trabajo que obtiene y guarda los datos de un jugador."""
        player_data = await self.fetch_player(player_id)
        if player_data:
            await self.save_player_data(player_id, player_data)

        # Actualiza la barra de progreso
        progress.update(task_id, advance=1)

    async def run(self):
        """Orquesta el proceso completo de scraping."""
        df = pd.read_csv(Path(self.input_dir) / "players.csv")
        self.player_ids = list(df[["id"]].drop_duplicates()["id"])
        total_ids = len(self.player_ids)
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            "•",
            TextColumn("{task.completed}/{task.total} players"),
            "•",
            TimeElapsedColumn(),
            "•",
            TimeRemainingColumn(),
            console=self.console,
        ) as progress:
            task_id = progress.add_task("[green]Scraping players...", total=total_ids)

            tasks = [self.worker(pid, progress, task_id) for pid in self.player_ids]
            await asyncio.gather(*tasks)

        # Imprimir resumen final
        elapsed_time = time.time() - self.start_time
        self.console.print("\n[bold green]✓ Scraping completado![/bold green]")
        self.console.print(f"[cyan]• Total de jugadores procesados:[/cyan] {total_ids}")
        self.console.print(f"[green]  - Exitosos:[/green] {self.stats['success']}")
        self.console.print(
            f"[yellow]  - No encontrados:[/yellow] {self.stats['not_found']}"
        )
        self.console.print(f"[red]  - Fallidos:[/red] {self.stats['failed']}")
        self.console.print(f"[cyan]• Tiempo total:[/cyan] {elapsed_time:.2f} segundos")
        if elapsed_time > 0:
            speed = total_ids / elapsed_time
            self.console.print(
                f"[cyan]• Velocidad media:[/cyan] {speed:.1f} players/segundo"
            )


def setup_logging(log_level: str = "INFO", verbose: bool = False):
    """Configura el logging para guardar en archivo y mostrar en consola con rich."""
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"scraper_{int(time.time())}.log"

    handlers: List[logging.Handler] = [logging.FileHandler(log_file, encoding="utf-8")]
    if verbose:
        # Si es verbose, usa RichHandler para una salida bonita en consola
        handlers.append(
            RichHandler(console=Console(), show_time=False, show_path=False)
        )

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )

    # Reducir el ruido de librerías de terceros
    logging.getLogger("aiohttp").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)

    return log_file


async def main():
    competition = "premier"  # Cambia esto según la competición que quieras analizar
    parser = argparse.ArgumentParser(
        description="Scraper asíncrono para datos de jugadores de Mister Fantasy."
    )
    parser.add_argument(
        "-i",
        "--input",
        default=f"clean_data/players_data_{competition}",
        help="Directorio de entrada que contiene el CSV con los players y sus equipos.",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=f"raw_data/players_data_stats_{competition}",
        help="Directorio de salida.",
    )
    parser.add_argument(
        "--max-concurrent",
        type=int,
        default=50,
        help="Máximo de peticiones concurrentes.",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Nivel de logging.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Muestra logs detallados en consola (puede interferir con la barra de progreso).",
    )

    args = parser.parse_args()
    console = Console()

    log_file = setup_logging(log_level=args.log_level, verbose=args.verbose)

    console.print("[bold blue]🕷️  Mister Fantasy Scraper 🕷️[/bold blue]")
    console.print(f"[cyan]📁 Directorio de salida:[/cyan] {args.output}")
    console.print(f"[cyan]📋 Archivo de log:[/cyan] {log_file}")
    console.print(f"[cyan]⚡ Peticiones concurrentes:[/cyan] {args.max_concurrent}")
    console.print()

    async with MisterFantasyScraper(
        output_dir=args.output,
        max_concurrent=args.max_concurrent,
        console=console,
        input_dir=args.input,
    ) as scraper:
        await scraper.run()


if __name__ == "__main__":
    asyncio.run(main())
