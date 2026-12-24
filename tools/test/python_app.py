# A small Python program, made into a .exe by the test (see .github/workflows/test-apps.yml).
import os
import platform
import socket
import sys


def can(f):
    try:
        f()
        return "yes"
    except Exception as e:
        return "no (" + type(e).__name__ + ")"


text = (f"Python {platform.python_version()} on {platform.platform()} | sees your Documents: "
        f"{can(lambda: open(os.environ.get('SECRET', 'Z:/home/t/Documents/secret.txt')).read())} | internet: "
        f"{can(lambda: socket.create_connection(('github.com', 443), 8).close())}")
with open(os.path.join(os.path.expanduser("~"), "result.txt"), "w") as f:
    f.write(text)
if sys.stdout:
    print(text)
    input("Press Enter")
else:
    import tkinter
    w = tkinter.Tk()
    w.title("My Python app")
    tkinter.Label(w, text="Hello from a Python .exe\n\n" + text.replace(" | ", "\n"), padx=30, pady=30).pack()
    w.mainloop()
