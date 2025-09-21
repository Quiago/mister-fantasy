#!/usr/bin/env python3
import argparse
import logging
import time
from pathlib import Path
from typing import List

import pandas as pd
import plotly.graph_objects as go
from rich.console import Console
from rich.logging import RichHandler

class DataVisualizer:
    """
    Creates interactive visualizations from the cleaned player data.
    """

    def __init__(self, input_file: str, output_file: str, console: Console):
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        self.console = console
        self.logger = logging.getLogger(__name__)

    def _load_and_prepare_data(self) -> pd.DataFrame:
        """Loads and prepares the DataFrame for visualization."""
        self.console.print(f"[cyan]Loading data from:[/cyan] {self.input_file}")
        try:
            df_players = pd.read_csv(self.input_file)
            # Assumes 'team_with_players.csv' is in the same directory as the input file
            team_file_path = self.input_file.parent / "team_with_players.csv"
            df_teams_and_players = pd.read_csv(team_file_path)

            # --- Merge dataframes to get the latest market values and streak info ---
            df = pd.merge(df_players, df_teams_and_players[["id", "value", "prev_value", "streak", "streak_sum"]], how="inner", on="id")

            # --- Visualization-specific cleaning ---
            df = df.dropna(subset=['last_season_total_points', 'value', 'last_season_avg_points'])
            #df = df[df['value'] > 1_000_000] # Keep most players for the interactive filter

            # --- Create the efficiency metric ---
            df['points_per_million'] = (df['last_season_total_points'] / df['value']) * 1_000_000
            
            # --- FIX: Create a non-negative column for bubble size ---
            df['bubble_size'] = df['last_season_avg_points'].clip(lower=0)

            # Map positions for the plot legend
            position_map = {1: 'Goalkeeper', 2: 'Defender', 3: 'Midfielder', 4: 'Forward'}
            df['position_str'] = df['position'].map(position_map).fillna('Unknown')
            
            self.logger.info(f"Data loaded and prepared. {len(df)} players are valid for analysis.")
            return df
        except FileNotFoundError:
            self.logger.error(f"Input file not found at {self.input_file} or {team_file_path}")
            self.console.print(f"[bold red]Error: File not found. Make sure the path '{self.input_file}' is correct and 'team_with_players.csv' is in the same folder.[/bold red]")
            return pd.DataFrame()

    def _create_efficiency_plot(self, df: pd.DataFrame):
        """Creates the interactive four-quadrant bubble chart."""
        self.console.print("[cyan]Generating efficiency plot (Points vs. Value)...[/cyan]")

        avg_points = df['last_season_total_points'].mean()
        avg_value = df['value'].mean()
        
        fig = go.Figure()

        # --- INTERACTIVE POINTS SLIDER ---
        point_steps = sorted(list(df['last_season_total_points'].quantile([0, .25, .5, .6, .7, .8, .9, .95]).astype(int).unique()))
        
        for step in point_steps:
            df_filtered = df[df.last_season_total_points >= step]
            color_map = {'Goalkeeper': '#EF553B', 'Defender': '#636EFA', 'Midfielder': '#00CC96', 'Forward': '#AB63FA'}
            for pos in sorted(df['position_str'].unique()):
                if pos in df_filtered['position_str'].unique():
                    df_pos = df_filtered[df_filtered.position_str == pos]
                    fig.add_trace(
                        go.Scatter(
                            x=df_pos["value"],
                            y=df_pos["last_season_total_points"],
                            mode='markers',
                            marker=dict(
                                size=df_pos["bubble_size"] * 2, # Use the safe bubble_size
                                color=color_map.get(pos),
                                sizemode='area',
                                sizemin=4,
                            ),
                            name=pos,
                            customdata=df_pos[['name', 'team_name', 'points_per_million']],
                            hovertemplate="<br>".join([
                                "<b>%{customdata[0]}</b> (%{customdata[1]})",
                                "Points: %{y}",
                                "Value: €%{x:,.0f}",
                                "Points per Million: %{customdata[2]:.0f}",
                                "<extra></extra>"
                            ]),
                            visible=(step == point_steps[0])
                        )
                    )

        steps = []
        num_positions = len(df['position_str'].unique())
        for i, step_val in enumerate(point_steps):
            visibility = [False] * (len(point_steps) * num_positions)
            start_index = i * num_positions
            end_index = start_index + num_positions
            for j in range(start_index, end_index):
                if j < len(visibility):
                    visibility[j] = True

            step = dict(method="update", args=[{"visible": visibility}], label=f"{step_val}+ Points")
            steps.append(step)

        sliders = [dict(active=0, currentvalue={"prefix": "Minimum Points Filter: "}, pad={"t": 50}, steps=steps)]
        
        quadrant_shapes = [
            go.layout.Shape(type="rect", xref="x", yref="y", x0=0, y0=avg_points, x1=avg_value, y1=df['last_season_total_points'].max()*1.1, fillcolor="#2ca02c", opacity=0.1, layer="below", line_width=0),
            go.layout.Shape(type="rect", xref="x", yref="y", x0=avg_value, y0=avg_points, x1=df['value'].max()*1.1, y1=df['last_season_total_points'].max()*1.1, fillcolor="#1f77b4", opacity=0.1, layer="below", line_width=0),
            go.layout.Shape(type="rect", xref="x", yref="y", x0=avg_value, y0=0, x1=df['value'].max()*1.1, y1=avg_points, fillcolor="#d62728", opacity=0.1, layer="below", line_width=0),
            go.layout.Shape(type="rect", xref="x", yref="y", x0=0, y0=0, x1=avg_value, y1=avg_points, fillcolor="#7f7f7f", opacity=0.1, layer="below", line_width=0),
        ]
        
        joyas_ocultas = df[(df['value'] < avg_value) & (df['last_season_total_points'] > avg_points)].nlargest(1, 'points_per_million')
        superestrellas = df[(df['value'] > avg_value) & (df['last_season_total_points'] > avg_points)].nlargest(1, 'last_season_total_points')
        sobrevalorados = df[(df['value'] > avg_value) & (df['last_season_total_points'] < avg_points)].nsmallest(1, 'points_per_million')
        
        player_annotations = [
            go.layout.Annotation(x=player.value, y=player.last_season_total_points, text=f"<b>{player.name}</b>", arrowhead=2, showarrow=True, ax=-40, ay=-40, font=dict(size=11, color="white"), bgcolor="rgba(0,0,0,0.5)")
            for player in pd.concat([joyas_ocultas, superestrellas, sobrevalorados]).itertuples()
        ]

        quadrant_annotations = [
            go.layout.Annotation(x=avg_value*0.1, y=df['last_season_total_points'].max(), text="<b>⭐ Hidden Gems</b>", showarrow=False, font=dict(color="#2ca02c", size=16)),
            go.layout.Annotation(x=df['value'].max(), y=df['last_season_total_points'].max(), text="<b>✨ Superstars</b>", showarrow=False, font=dict(color="#1f77b4", size=16)),
            go.layout.Annotation(x=avg_value*0.1, y=df['last_season_total_points'].min(), text="<b>♟️ Squad Players</b>", showarrow=False, font=dict(color="#7f7f7f", size=16)),
            go.layout.Annotation(x=df['value'].max(), y=df['last_season_total_points'].min(), text="<b>⚠️ Overvalued</b>", showarrow=False, font=dict(color="#d62728", size=16)),
        ]

        fig.update_layout(
            template="plotly_dark",
            title="<b>Player Efficiency Analysis: Points vs. Market Value</b><br><sub>Use the slider to filter by points. Drag to zoom and explore.</sub>",
            xaxis_title="<b>Market Value</b>",
            yaxis_title="<b>Total Points (Last Season)</b>",
            legend_title_text='<b>Position</b>',
            title_x=0.5,
            title_font_size=20,
            font=dict(family="Arial, sans-serif"),
            xaxis=dict(gridcolor='rgba(255, 255, 255, 0.1)'),
            yaxis=dict(gridcolor='rgba(255, 255, 255, 0.1)'),
            xaxis_tickvals=list(range(0, int(df['value'].max()) + 10000000, 10000000)),
            xaxis_ticktext=[f"€{v/1_000_000:.0f}M" for v in range(0, int(df['value'].max()) + 10000000, 10000000)],
            legend=dict(bgcolor='rgba(0,0,0,0)', bordercolor='grey'),
            shapes=quadrant_shapes,
            annotations=player_annotations + quadrant_annotations,
            sliders=sliders
        )
        
        try:
            self.output_file.parent.mkdir(parents=True, exist_ok=True)
            fig.write_html(self.output_file)
            self.logger.info(f"Chart successfully saved to {self.output_file}")
        except Exception as e:
            self.logger.exception("Error saving the chart HTML file.")
            self.console.print(f"[bold red]Error saving file: {e}[/bold red]")

    def generate_visualization(self):
        """Orchestrates the creation and saving of the visualization."""
        start_time = time.time()
        df = self._load_and_prepare_data()
        
        if not df.empty:
            self._create_efficiency_plot(df)
            elapsed_time = time.time() - start_time
            self.console.print("\n[bold green]✓ Interactive visualization created![/bold green]")
            self.console.print(f"[cyan]• HTML file saved at:[/cyan] {self.output_file.resolve()}")
            self.console.print(f"[cyan]• Total time:[/cyan] {elapsed_time:.2f} seconds")

def setup_logging(log_level: str = "INFO"):
    """Configures basic logging."""
    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"visualizer_{int(time.time())}.log"

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(log_file, encoding="utf-8")],
    )
    logging.getLogger("pandas").setLevel(logging.WARNING)
    return log_file

def main():
    parser = argparse.ArgumentParser(description="Generates interactive visualizations from player data.")
    parser.add_argument("-i", "--input", default="clean_data/players_data_premier/players.csv", help="Path to the cleaned players CSV file.")
    parser.add_argument("-o", "--output", default="visualization/player_efficiency_plot_en.html", help="Output HTML file path for the plot.")
    
    args = parser.parse_args()
    console = Console()
    
    log_file = setup_logging()

    console.print("[bold blue]📊 Data Visualization Generator 📊[/bold blue]")
    console.print(f"[cyan]📁 Input data:[/cyan] {args.input}")
    console.print(f"[cyan]💾 Output plot:[/cyan] {args.output}")
    console.print(f"[cyan]📋 Log file:[/cyan] {log_file}")
    console.print()

    visualizer = DataVisualizer(
        input_file=args.input,
        output_file=args.output,
        console=console,
    )
    visualizer.generate_visualization()

if __name__ == "__main__":
    main()

