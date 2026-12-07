"""Built-in file and directory commands used by OPSH."""
import os
import shutil
from pathlib import Path


def cmd_list(args):
    path = Path(args[0]).expanduser() if args else Path.cwd()
    try:
        for item in sorted(path.iterdir()):
            print(item.name)
    except FileNotFoundError:
        print("Erreur : dossier introuvable")
    except NotADirectoryError:
        print("Erreur : le chemin indiqué n'est pas un dossier")
    except PermissionError:
        print("Erreur : accès refusé")


def cmd_show(args):
    if not args:
        print("Erreur : veuillez préciser un fichier")
        return
    try:
        with open(args[0], "r", encoding="utf-8") as file:
            print(file.read(), end="")
    except FileNotFoundError:
        print("Erreur : fichier introuvable")
    except PermissionError:
        print("Erreur : accès refusé")
    except IsADirectoryError:
        print("Erreur : le chemin indiqué est un dossier")
    except UnicodeDecodeError:
        print("Erreur : le fichier n'est pas un fichier texte UTF-8")


def cmd_copy(args):
    if len(args) < 2:
        print("Erreur : utilisation : copy source destination")
        return
    try:
        shutil.copy2(args[0], args[1])
        print("Fichier copié avec succès")
    except FileNotFoundError:
        print("Erreur : fichier source ou dossier destination introuvable")
    except PermissionError:
        print("Erreur : accès refusé")
    except IsADirectoryError:
        print("Erreur : le chemin source est un dossier")
    except OSError as error:
        print(f"Erreur : {error}")


def cmd_move(args):
    if len(args) < 2:
        print("Erreur : utilisation : move source destination")
        return
    try:
        shutil.move(args[0], args[1])
        print("Fichier déplacé avec succès")
    except FileNotFoundError:
        print("Erreur : fichier source ou dossier destination introuvable")
    except PermissionError:
        print("Erreur : accès refusé")
    except OSError as error:
        print(f"Erreur : {error}")


def cmd_del(args):
    if not args:
        print("Erreur : veuillez préciser un fichier")
        return
    try:
        os.remove(args[0])
        print("Fichier supprimé avec succès")
    except FileNotFoundError:
        print("Erreur : fichier introuvable")
    except PermissionError:
        print("Erreur : accès refusé")
    except IsADirectoryError:
        print("Erreur : le chemin indiqué est un dossier (utilisez une commande adaptée)")
    except OSError as error:
        print(f"Erreur : {error}")


def cmd_newdir(args):
    if not args:
        print("Erreur : veuillez préciser le nom du dossier")
        return
    try:
        os.mkdir(args[0])
        print("Dossier créé avec succès")
    except FileExistsError:
        print("Erreur : ce chemin existe déjà")
    except FileNotFoundError:
        print("Erreur : le dossier parent n'existe pas")
    except PermissionError:
        print("Erreur : accès refusé")


def cmd_newfile(args):
    if not args:
        print("Erreur : veuillez préciser le nom du fichier")
        return
    try:
        with open(args[0], "x", encoding="utf-8"):
            pass
        print("Fichier créé avec succès")
    except FileExistsError:
        print("Erreur : ce fichier existe déjà")
    except FileNotFoundError:
        print("Erreur : le dossier parent n'existe pas")
    except IsADirectoryError:
        print("Erreur : le chemin indiqué est un dossier")
    except PermissionError:
        print("Erreur : accès refusé")
