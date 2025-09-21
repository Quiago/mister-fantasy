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

# --- Columnas Relevantes para el CSV Final ---
# Define las columnas que quieres extraer para tu análisis.
# pd.json_normalize aplanará 'match_info' a 'match_info_is_home', etc.
RELEVANT_COLUMNS = [
    'id', 'name', 'position', 'id_team', 'points', 'avg', 'id_competition',
    'value', 'prev_value', 'clause', 'clausesRank', 'streak', 'streak_sum'
]

class JsonToCsvConverter:
    """
    Lee archivos JSON con datos de jugadores de un directorio, los procesa
    y los consolida en un único archivo CSV.
    """

    def __init__(self, input_dir: str, output_file: str, console: Console):
        self.input_dir = Path(input_dir)
        self.output_file = Path(output_file)
        self.console = console
        self.logger = logging.getLogger(__name__)
        self.all_players_data: List[Dict[str, Any]] = []

    def _read_json_file(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """Lee y decodifica un único archivo JSON."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            self.logger.error(f"Error decodificando JSON en el archivo: {file_path}")
        except FileNotFoundError:
            self.logger.error(f"Archivo no encontrado: {file_path}")
        except Exception as e:
            self.logger.exception(f"Error inesperado al leer {file_path}: {e}")
        return None

    def process_directory(self):
        """
        Orquesta el proceso de leer todos los JSON, procesarlos y guardarlos en CSV.
        """
        start_time = time.time()
        self.console.print(f"[cyan]Buscando archivos .json en:[/cyan] {self.input_dir}")
        
        json_files = list(self.input_dir.glob("*.json"))
        if not json_files:
            self.console.print(f"[bold red]Error: No se encontraron archivos .json en '{self.input_dir}'.[/bold red]")
            return

        self.console.print(f"[green]Se encontraron {len(json_files)} archivos. Procesando...[/green]")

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
            task = progress.add_task("[green]Procesando archivos JSON...", total=len(json_files))

            for file_path in json_files:
                file_content = self._read_json_file(file_path)
                if file_content:
                    # Extrae la lista de jugadores de la estructura anidada
                    players = file_content.get("data", {}).get("players", [])
                    if players:
                        self.all_players_data.extend(players)
                progress.update(task, advance=1)

        if not self.all_players_data:
            self.console.print("[bold yellow]Advertencia: No se extrajeron datos de jugadores de ningún archivo.[/bold yellow]")
            return

        self.console.print(f"\n[cyan]Total de {len(self.all_players_data)} registros de jugadores encontrados.[/cyan]")
        self.console.print("[cyan]Convirtiendo a formato tabular y guardando en CSV...[/cyan]")

        try:
            # Usar pandas para aplanar y convertir a DataFrame
            df = pd.json_normalize(self.all_players_data, sep='_')

            # Filtrar solo las columnas que existen en el DataFrame
            existing_columns = [col for col in RELEVANT_COLUMNS if col in df.columns]
            df_filtered = df[existing_columns]
            df_filtered = df_filtered.sort_values(by=["id_team", "position"], ascending=True).reset_index(drop=True)
            # Asegurarse de que el directorio de salida exista
            self.output_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Guardar en CSV
            df_filtered.to_csv(self.output_file, index=False, encoding='utf-8')

            elapsed_time = time.time() - start_time
            self.console.print("\n[bold green]✓ Proceso completado con éxito![/bold green]")
            self.console.print(f"[cyan]• Archivo CSV guardado en:[/cyan] {self.output_file}")
            self.console.print(f"[cyan]• Tiempo total:[/cyan] {elapsed_time:.2f} segundos")

        except Exception as e:
            self.logger.exception("Ocurrió un error al crear el archivo CSV.")
            self.console.print(f"[bold red]Error: {e}[/bold red]")


def setup_logging(log_level: str = "INFO", verbose: bool = False):
    """Configura el logging para guardar en archivo y mostrar en consola con rich."""
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"converter_{int(time.time())}.log"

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
    competition = "premier"
    parser = argparse.ArgumentParser(description="Convierte datos de jugadores de Mister Fantasy de JSON a un único archivo CSV.")
    parser.add_argument("-i", "--input", default=f"raw_data/players_data_offset_{competition}", help="Directorio de entrada que contiene los archivos JSON.")
    parser.add_argument("-o", "--output", default=f"clean_data/players_data_{competition}/team_with_players.csv", help="Ruta del archivo CSV de salida.")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO", help="Nivel de logging.")
    parser.add_argument("--verbose", action="store_true", help="Muestra logs detallados en consola.")

    args = parser.parse_args()
    console = Console()
    
    log_file = setup_logging(log_level=args.log_level, verbose=args.verbose)

    console.print("[bold blue]📊  Conversor de JSON a CSV de Mister Fantasy 📊[/bold blue]")
    console.print(f"[cyan]📁 Directorio de entrada:[/cyan] {args.input}")
    console.print(f"[cyan]💾 Archivo de salida:[/cyan] {args.output}")
    console.print(f"[cyan]📋 Archivo de log:[/cyan] {log_file}")
    console.print()

    converter = JsonToCsvConverter(
        input_dir=args.input,
        output_file=args.output,
        console=console,
    )
    converter.process_directory()


if __name__ == "__main__":
    main()
