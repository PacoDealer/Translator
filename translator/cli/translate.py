import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import typer
from backend.graph import build_graph
from backend.models import TranslationJob

app = typer.Typer(help="Literary novel translator — KR/ZH/JA → EN")


@app.command()
def translate(
    input_file: Path = typer.Argument(..., help="Path to .txt file to translate"),
    lang: str = typer.Option("zh", "--lang", "-l", help="Source language: zh, ko, ja"),
    novel_id: str = typer.Option("default", "--novel-id", "-n", help="Novel identifier (scopes glossary + memory)"),
    chapter: int = typer.Option(1, "--chapter", "-c", help="Chapter number"),
    model: str = typer.Option("qwen3:8b", "--model", "-m", help="Ollama model name"),
    output: Path = typer.Option(None, "--output", "-o", help="Output file path"),
):
    source_text = input_file.read_text(encoding="utf-8")
    typer.echo(f"Translating '{novel_id}' ch.{chapter} ({lang}→en) with {model}...")

    graph = build_graph()
    result = graph.invoke({
        "job": TranslationJob(source_text=source_text, source_lang=lang, chapter_number=chapter, novel_id=novel_id),
        "model": model,
        "iterations": 0,
    })

    out_path = output or input_file.with_stem(input_file.stem + "_translated")
    out_path.write_text(result["draft"], encoding="utf-8")

    typer.echo(f"Quality score : {result['quality_score']}/100")
    typer.echo(f"New terms     : {len(result.get('new_terms', []))}")
    typer.echo(f"Output        : {out_path}")


if __name__ == "__main__":
    app()
