import click
from flask.cli import with_appcontext

@click.command("create-db")
@with_appcontext
def create_db():
    from app import db   # ✅ IMPORT INSIDE FUNCTION (fix)
    db.create_all()
    click.echo("✅ Database tables created")