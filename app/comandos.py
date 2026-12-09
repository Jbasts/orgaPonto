"""Comandos de linha de comando (flask <comando>)."""
import os

import click
from flask import Flask

from app.services.seed_service import SeedErro, executar_seed


def registrar_comandos(app: Flask) -> None:
    @app.cli.command("seed")
    def seed() -> None:
        """Cria jornada padrão, local da sede e o admin do .env."""
        try:
            for msg in executar_seed(dict(os.environ)):
                click.echo(msg)
        except SeedErro as erro:
            raise click.ClickException(str(erro)) from erro
