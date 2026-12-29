"""Disponibiliza as skills do GUIA no Codex sem copiar arquivos."""
import os
import subprocess
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
origem = raiz / ".claude" / "skills"
pasta = raiz / ".agents"
atalho = pasta / "skills"

if not origem.is_dir() or pasta.resolve() != pasta:
    raise SystemExit("Confira as pastas .claude/skills e .agents antes de continuar.")
pasta.mkdir(exist_ok=True)
if os.path.lexists(atalho):
    if atalho.resolve() != origem:
        raise SystemExit("Já existe outro destino em .agents/skills. Nada foi substituído.")
elif os.name == "nt":
    subprocess.run(["cmd", "/d", "/c", "mklink", "/J", ".agents\\skills",
                    ".claude\\skills"], cwd=raiz, check=True)
else:
    atalho.symlink_to("../.claude/skills", target_is_directory=True)
print(f"{len(list(atalho.glob('*/SKILL.md')))} skills disponíveis em .agents/skills.")
