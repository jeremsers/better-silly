"""Garde-fou AST des frontières d'imports du monorepo `v2.1.0` (`MONO-01.2`).

Graphe de dépendance unidirectionnel strict :
    apps/* -> packages/audit_harness -> packages/cognitive_core -> packages/schemas

Règles vérifiées sur l'AST Python de tous les fichiers `.py` sous `packages/` et `apps/` :
1. Aucun module dans `packages/*` ne peut importer depuis `apps/*` ni `backend/*`.
2. Hiérarchie interne stricte entre les 5 packages :
   - `packages/schemas`         : aucune dépendance vers un autre package.
   - `packages/cognitive_core`  : autorisé uniquement `packages.schemas`.
   - `packages/llm_runtime`     : autorisé uniquement `packages.schemas`.
   - `packages/memory_topology` : autorisé uniquement `packages.schemas`, `packages.cognitive_core`.
   - `packages/audit_harness`   : autorisé `packages.schemas`, `packages.cognitive_core`,
                                  `packages.memory_topology`, `packages.llm_runtime`.
3. Isolation verticale stricte inter-apps :
   - Aucune app sous `apps/<app_a>/` ne peut importer depuis une autre app `apps/<app_b>/`
     (en particulier `apps/exocortex` <-> `apps/rpg_engine` strictement interdit).

Code de sortie : `0` si 0 violation, `1` sinon (avec rapport détaillé par fichier et ligne).
"""

from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

PACKAGE_ALLOWED_DEPS: dict[str, set[str]] = {
    "schemas": set(),
    "cognitive_core": {"schemas"},
    "llm_runtime": {"schemas"},
    "memory_topology": {"schemas", "cognitive_core"},
    "audit_harness": {"schemas", "cognitive_core", "memory_topology", "llm_runtime"},
}


@dataclass(frozen=True)
class BoundaryViolation:
    file_path: str
    lineno: int
    imported_module: str
    rule: str

    def format(self) -> str:
        return f"{self.file_path}:{self.lineno}: [{self.rule}] import interdit `{self.imported_module}`"


def _iter_imported_modules(tree: ast.AST) -> list[tuple[int, str]]:
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                found.append((node.lineno, node.module))
    return found


def check_monorepo_boundaries(root: Path | str = ".") -> list[BoundaryViolation]:
    """Analyse l'AST Python de `packages/` et `apps/` sous `root` et retourne la liste des violations."""
    repo_root = Path(root).resolve()
    violations: list[BoundaryViolation] = []

    # 1. Vérification des packages/
    packages_dir = repo_root / "packages"
    if packages_dir.exists():
        for py_file in sorted(packages_dir.rglob("*.py")):
            rel = py_file.relative_to(repo_root)
            parts = rel.parts
            if len(parts) < 2:
                continue
            pkg_name = parts[1]
            if pkg_name == "__init__.py" or pkg_name.startswith("__"):
                continue

            tree = ast.parse(py_file.read_text(encoding="utf-8-sig"), filename=str(rel))
            allowed = PACKAGE_ALLOWED_DEPS.get(pkg_name, set())

            for lineno, mod in _iter_imported_modules(tree):
                mod_parts = mod.split(".")
                top = mod_parts[0]
                if top == "apps":
                    violations.append(
                        BoundaryViolation(
                            rel.as_posix(),
                            lineno,
                            mod,
                            "NO_PACKAGES_TO_APPS",
                        )
                    )
                elif top == "backend":
                    violations.append(
                        BoundaryViolation(
                            rel.as_posix(),
                            lineno,
                            mod,
                            "NO_PACKAGES_TO_LEGACY_BACKEND",
                        )
                    )
                elif top == "packages" and len(mod_parts) >= 2:
                    target_pkg = mod_parts[1]
                    if target_pkg != pkg_name and target_pkg not in allowed:
                        violations.append(
                            BoundaryViolation(
                                rel.as_posix(),
                                lineno,
                                mod,
                                f"DISALLOWED_PACKAGE_DEP({pkg_name}->{target_pkg})",
                            )
                        )

    # 2. Vérification de l'isolation inter-apps sous apps/
    apps_dir = repo_root / "apps"
    if apps_dir.exists():
        for py_file in sorted(apps_dir.rglob("*.py")):
            rel = py_file.relative_to(repo_root)
            parts = rel.parts
            if len(parts) < 2:
                continue
            app_name = parts[1]
            if app_name == "__init__.py" or app_name.startswith("__"):
                continue

            tree = ast.parse(py_file.read_text(encoding="utf-8-sig"), filename=str(rel))
            for lineno, mod in _iter_imported_modules(tree):
                mod_parts = mod.split(".")
                if mod_parts[0] == "apps" and len(mod_parts) >= 2:
                    target_app = mod_parts[1]
                    if target_app != app_name:
                        violations.append(
                            BoundaryViolation(
                                rel.as_posix(),
                                lineno,
                                mod,
                                f"NO_CROSS_APP_IMPORT({app_name}->{target_app})",
                            )
                        )

    return violations


def main(argv: list[str] | None = None) -> int:
    root = Path(argv[0]) if argv else Path(".")
    violations = check_monorepo_boundaries(root)
    if violations:
        print(f"[BOUNDARY CHECK FAILED] {len(violations)} violation(s) détectée(s) :", file=sys.stderr)
        for v in violations:
            print(f"  - {v.format()}", file=sys.stderr)
        return 1
    pkg_count = len(list((root / "packages").rglob("*.py"))) if (root / "packages").exists() else 0
    app_count = len(list((root / "apps").rglob("*.py"))) if (root / "apps").exists() else 0
    print(f"[BOUNDARY CHECK OK] 0 violation ({pkg_count} fichiers packages/, {app_count} fichiers apps/).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
