"""Interactively rotate the local development role using PostgreSQL's client."""

import subprocess


if __name__ == "__main__":
    subprocess.run(
        ["psql", "-X", "-h", "localhost", "-p", "5432", "-U", "media_user",
         "-d", "media_intelligence", "-c", r"\password media_user"],
        check=True,
    )
