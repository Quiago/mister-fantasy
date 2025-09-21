#!/usr/bin/env python3
import argparse
import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from rich.console import Console
from rich.logging import RichHandler
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)

class JsonDataCleaner:
    """
    Lee archivos JSON de jugadores, extrae los datos más relevantes de la
    estructura anidada y los consolida en un único archivo CSV limpio.
    """

    def __init__(self, input_dir: str, output_file: str, console: Console):
        self.input_dir = Path(input_dir)
        self.output_file = Path(output_file)
        self.console = console
        self.logger = logging.getLogger(__name__)
        self.cleaned_players_data: List[Dict[str, Any]] = []

    def _clean_single_player_data(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extrae y aplana los campos relevantes de la estructura JSON de un jugador.
        """
        try:
            player_base = data.get("data", {}).get("player", {})
            if not player_base:
                return None

            data_root = data.get("data", {})
            player_extra = data_root.get("player_extra", {})
            points_history_summary = data_root.get("points_history", [{}])[0]
            player_id_str = str(player_base.get("id", ""))
            
            next_match = data_root.get("next_match", {}).get(player_id_str, {})
            home_stats = data_root.get("home", {}).get(player_id_str, {})
            away_stats = data_root.get("away", {}).get(player_id_str, {})
            clause_data = player_base.get("clause", {})

            # --- Extracción y limpieza de los historiales completos ---
            all_points_history_raw = data_root.get("points_history", [])
            # Eliminamos la URL del logo porque no aporta valor al modelo
            all_points_history_clean = [
                {k: v for k, v in season.items() if k != "teamLogoUrl"}
                for season in all_points_history_raw
            ]
            all_values_history = data_root.get("values_chart", {}).get("points", [])

            cleaned_data = {
                # --- Player Base Info ---
                "player_id": player_base.get("id"),
                "name": player_base.get("name"),
                "position": player_base.get("position"),
                
                # --- Team Info ---
                "team_id": player_base.get("team", {}).get("id"),
                "team_name": player_base.get("team", {}).get("name"),

                # --- Bio Info ---
                "age": player_base.get("bio", {}).get("age"),
                "country": player_base.get("bio", {}).get("country", {}).get("country"),
                "height": player_base.get("bio", {}).get("height"),

                # --- Extra Stats ---
                "matches_played": player_extra.get("matches"),
                "goals": player_extra.get("goals"),
                "cards": player_extra.get("cards"),

                # --- Points History Summary (última temporada) ---
                "last_season_avg_points": points_history_summary.get("avg"),
                "last_season_total_points": points_history_summary.get("points"),

                # --- Home vs Away Performance ---
                "home_avg": home_stats.get("avg"),
                "away_avg": away_stats.get("avg"),

                # --- Clause Info (Game Mechanics) ---
                "clause_value": clause_data.get("value"),
                "clause_tier": clause_data.get("tier"),

                # --- Next Match Info ---
                "next_match_place": next_match.get("place"),
                "next_match_rival_id": next_match.get("id_home") if next_match.get("place") == "Fuera" else next_match.get("id_away"),
                "next_match_rival_name": next_match.get("home") if next_match.get("place") == "Fuera" else next_match.get("away"),
            
                # --- HISTORIALES COMPLETOS (LA MAGIA) ---
                # Guardamos la lista completa como una cadena de texto JSON
                "full_points_history": json.dumps(all_points_history_clean),
                "full_values_history": json.dumps(all_values_history),
            }
            return cleaned_data
            
        except Exception as e:
            player_id = data.get("data", {}).get("player", {}).get("id", "desconocido")
            self.logger.exception(f"Error procesando datos para el jugador ID {player_id}: {e}")
            return None

    def process_directory(self):
        """
        Orquesta el proceso de leer, limpiar y guardar los datos.
        """
        start_time = time.time()
        self.console.print(f"[cyan]Buscando archivos .json en:[/cyan] {self.input_dir}")
        
        json_files = list(self.input_dir.glob("*.json"))
        if not json_files:
            self.console.print(f"[bold red]Error: No se encontraron archivos .json en '{self.input_dir}'.[/bold red]")
            return

        self.console.print(f"[green]Se encontraron {len(json_files)} archivos. Limpiando y procesando...[/green]")

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            "•",
            TextColumn("Archivos: {task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=self.console,
        ) as progress:
            task = progress.add_task("[green]Limpiando datos de jugadores...", total=len(json_files))

            for file_path in json_files:
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = json.load(f)
                    
                    cleaned_player = self._clean_single_player_data(content)
                    if cleaned_player:
                        self.cleaned_players_data.append(cleaned_player)
                except Exception as e:
                    self.logger.error(f"No se pudo procesar el archivo {file_path}: {e}")
                
                progress.update(task, advance=1)

        if not self.cleaned_players_data:
            self.console.print("[bold yellow]Advertencia: No se pudieron extraer datos limpios de ningún archivo.[/bold yellow]")
            return

        self.console.print(f"\n[cyan]Total de {len(self.cleaned_players_data)} jugadores procesados.[/cyan]")
        self.console.print("[cyan]Guardando datos limpios en CSV...[/cyan]")

        try:
            df = pd.DataFrame(self.cleaned_players_data)
            df = df.sort_values(by=["team_id", "position"], ascending=True).reset_index(drop=True)
            self.output_file.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(self.output_file, index=False, encoding='utf-8')

            elapsed_time = time.time() - start_time
            self.console.print("\n[bold green]✓ Proceso de limpieza completado![/bold green]")
            self.console.print(f"[cyan]• Archivo CSV guardado en:[/cyan] {self.output_file}")
            self.console.print(f"[cyan]• Tiempo total:[/cyan] {elapsed_time:.2f} segundos")

        except Exception as e:
            self.logger.exception("Ocurrió un error al crear el archivo CSV final.")
            self.console.print(f"[bold red]Error al guardar CSV: {e}[/bold red]")


def setup_logging(log_level: str = "INFO", verbose: bool = False):
    """Configura el logging para guardar en archivo y mostrar en consola con rich."""
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"cleaner_{int(time.time())}.log"

    handlers: List[logging.Handler] = [logging.FileHandler(log_file, encoding="utf-8")]
    if verbose:
        handlers.append(RichHandler(console=Console(), show_time=False, show_path=False))
    
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )
    logging.getLogger("pandas").setLevel(logging.WARNING)
    
    return log_file


def main():
    competition="premier"
    parser = argparse.ArgumentParser(description="Limpia y procesa archivos JSON de jugadores de Mister Fantasy a un CSV.")
    parser.add_argument("-i", "--input", default=f"raw_data/players_data_stats_{competition}", help="Directorio de entrada que contiene los archivos JSON de jugadores.")
    parser.add_argument("-o", "--output", default=f"clean_data/players_data_{competition}/players.csv", help="Ruta del archivo CSV de salida.")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO", help="Nivel de logging.")
    parser.add_argument("--verbose", action="store_true", help="Muestra logs detallados en consola.")

    args = parser.parse_args()
    console = Console()
    
    log_file = setup_logging(log_level=args.log_level, verbose=args.verbose)

    console.print("[bold blue]🧹 Limpiador de Datos de Mister Fantasy 🧹[/bold blue]")
    console.print(f"[cyan]📁 Directorio de entrada:[/cyan] {args.input}")
    console.print(f"[cyan]💾 Archivo de salida:[/cyan] {args.output}")
    console.print(f"[cyan]📋 Archivo de log:[/cyan] {log_file}")
    console.print()

    cleaner = JsonDataCleaner(
        input_dir=args.input,
        output_file=args.output,
        console=console,
    )
    cleaner.process_directory()


if __name__ == "__main__":
    main()

