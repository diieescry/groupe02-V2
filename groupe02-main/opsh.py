"""OPSH: a small interactive shell for Linux/WSL."""
import os
import shlex
import signal
import subprocess
import sys
from contextlib import redirect_stdout, redirect_stderr

from parser import parse_command
from redirections import redirect_output
import importlib.util

spec = importlib.util.spec_from_file_location(
    "opsh_builtins", os.path.join(os.path.dirname(__file__), "builtins.py")
)
opsh_builtins = importlib.util.module_from_spec(spec)
spec.loader.exec_module(opsh_builtins)

history = []

BUILTINS = {
    "list": opsh_builtins.cmd_list,
    "show": opsh_builtins.cmd_show,
    "copy": opsh_builtins.cmd_copy,
    "move": opsh_builtins.cmd_move,
    "del": opsh_builtins.cmd_del,
    "newdir": opsh_builtins.cmd_newdir,
    "newfile": opsh_builtins.cmd_newfile,
}
ALIASES = {"ls": "list", "cat": "show", "cp": "copy", "mv": "move",
           "rm": "del", "mkdir": "newdir", "touch": "newfile"}


def completer(text, state):
    commands = ["go", "quit", "path", "say", "info", "past", "osinfo", *BUILTINS]
    matches = [cmd for cmd in commands if cmd.startswith(text)]
    return matches[state] if state < len(matches) else None


def osinfo():
    print("Systèmes d'Exploitation -- UIR/ESIN")


def info():
    print("""========== OPSH HELP ==========
go       : Changer de dossier
path     : Afficher le chemin courant
say      : Afficher un message
list     : Lister les fichiers
show     : Lire un fichier
copy     : Copier un fichier
move     : Déplacer ou renommer un fichier
del      : Supprimer un fichier
newdir   : Créer un dossier
newfile  : Créer un fichier
past     : Afficher l'historique
osinfo   : Informations du projet
quit     : Quitter OPSH
Redirections : <, >, >>    Pipe : ->    Arrière-plan : &
===============================""")


def builtin(args):
    command = args[0]
    if command in BUILTINS:
        BUILTINS[command](args[1:])
    elif command == "quit":
        print("Fermeture de OPSH...")
    elif command == "go":
        destination = os.path.expanduser(args[1] if len(args) > 1 else "~")
        try:
            os.chdir(destination)
        except OSError as error:
            print(f"Erreur : {error}")
    elif command == "path":
        print(os.getcwd())
    elif command == "say":
        print(" ".join(args[1:]))
    elif command == "info":
        info()
    elif command == "past":
        for number, item in enumerate(history, 1):
            print(number, item)
    elif command == "osinfo":
        osinfo()
    else:
        return False
    return True


def parse_redirections(args):
    command, input_file, output_file, append = [], None, None, False
    i = 0
    while i < len(args):
        token = args[i]
        if token in ("<", ">", ">>"):
            if i + 1 >= len(args) or args[i + 1] in ("<", ">", ">>", "->"):
                raise ValueError("Nom du fichier manquant après " + token)
            filename = args[i + 1]
            if token == "<":
                input_file = filename
            else:
                output_file, append = filename, token == ">>"
            i += 2
        else:
            command.append(token)
            i += 1
    if not command:
        raise ValueError("Commande manquante")
    return command, input_file, output_file, append


def _open_input(filename):
    return open(filename, "r", encoding="utf-8") if filename else None


def _external_command(args):
    """Run a command; return its exit status."""
    try:
        return subprocess.run(args, check=False).returncode
    except FileNotFoundError:
        print(f"OPSH : commande introuvable : {args[0]}", file=sys.stderr)
        return 127
    except PermissionError:
        print(f"OPSH : permission refusée : {args[0]}", file=sys.stderr)
        return 126


def execute(args, input_file=None, output_file=None, append=False, background=False):
    stdin = _open_input(input_file)
    stdout = open(output_file, "a" if append else "w", encoding="utf-8") if output_file else None
    try:
        process = subprocess.Popen(args, stdin=stdin, stdout=stdout)
        if background:
            print(f"[Background] PID: {process.pid}")
            return 0
        return process.wait()
    except FileNotFoundError:
        print(f"OPSH : commande introuvable : {args[0]}", file=sys.stderr)
        return 127
    except OSError as error:
        print(f"Erreur : {error}", file=sys.stderr)
        return 1
    finally:
        if stdin:
            stdin.close()
        if stdout:
            stdout.close()


def execute_pipe(left_args, right_args):
    if not left_args or not right_args:
        print("Erreur : commande manquante dans le pipe")
        return
    left = left_args
    right = right_args
    # Built-ins are not executable programs; the pipe is intended for OS commands.
    try:
        first = subprocess.Popen(left, stdout=subprocess.PIPE)
        try:
            second = subprocess.Popen(right, stdin=first.stdout)
        except Exception:
            first.terminate()
            first.wait()
            raise
        first.stdout.close()
        second.wait()
        first.wait()
    except FileNotFoundError as error:
        print(f"OPSH : commande introuvable : {error.filename}", file=sys.stderr)


def main():
    try:
        import readline
        readline.set_completer(completer)
        readline.parse_and_bind("tab: complete")
    except ImportError:
        pass

    # Reap completed background children to avoid zombie processes.
    if hasattr(signal, "SIGCHLD"):
        signal.signal(signal.SIGCHLD, lambda _sig, _frame: _reap_children())

    print("================================\n       OPSH - MINI SHELL\n       UIR / ESIN\n================================")
    while True:
        try:
            line = input("opsh> ")
            if not line.strip():
                continue
            history.append(line)
            args = parse_command(line)
            if not args:
                continue

            background = args[-1] == "&"
            if background:
                args = args[:-1]
            if not args:
                print("Erreur : commande manquante")
                continue

            if "->" in args:
                if background or args.count("->") != 1:
                    print("Erreur : un seul pipe est autorisé et le pipe en arrière-plan n'est pas pris en charge")
                    continue
                index = args.index("->")
                left, right = args[:index], args[index + 1:]
                if any(token in ("<", ">", ">>") for token in args):
                    print("Erreur : redirections et pipe ne peuvent pas être combinés dans cette version")
                    continue
                execute_pipe(left, right)
                continue

            args, input_file, output_file, append = parse_redirections(args)
            command = ALIASES.get(args[0], args[0])
            args[0] = command

            if command in ("quit", "go", "path", "say", "info", "past", "osinfo", *BUILTINS):
                if background:
                    print("Erreur : une commande interne ne peut pas être lancée en arrière-plan")
                    continue
                if input_file:
                    print("Erreur : redirection d'entrée non disponible pour les commandes internes")
                    continue
                target = open(output_file, "a" if append else "w", encoding="utf-8") if output_file else None
                try:
                    if target:
                        with redirect_stdout(target):
                            builtin(args)
                    else:
                        builtin(args)
                finally:
                    if target:
                        target.close()
                if command == "quit":
                    break
            else:
                execute(args, input_file, output_file, append, background)
        except KeyboardInterrupt:
            print("\nUtilisez quit pour quitter OPSH")
        except EOFError:
            print("\nFermeture de OPSH...")
            break
        except (ValueError, OSError) as error:
            print(f"Erreur : {error}")


def _reap_children():
    while True:
        try:
            pid, _status = os.waitpid(-1, os.WNOHANG)
            if pid == 0:
                break
        except ChildProcessError:
            break


if __name__ == "__main__":
    main()
