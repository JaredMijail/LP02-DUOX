import sys
import subprocess
'''
Script para imprimir el resultado del preprocesador, independiente del preprocedasor
Admite como un argumento un archivo, y lo retorna el archivo preprocesado como output.asm
Ejecución:
python3 01_preprocesador/preprocesadorScript.py pruebas/casos/cadenas.asm 
'''
def main(*args):
    print("Argumentos recibidos:", args)

    comando = ["python3", "01_preprocesador/pp.py", args[0]]

    resultado = subprocess.run(
        comando,
        capture_output=True,
        text=True
    )

    if resultado.returncode != 0:
        print("Error ejecutando pp.py:")
        print(resultado.stderr)
        sys.exit(resultado.returncode)

    with open("output.asm", "w", encoding="utf-8") as archivo:
        archivo.write(resultado.stdout)

    print("Resultado guardado en output.asm")

if __name__ == "__main__":
    # sys.argv[1:] toma los argumentos escritos en la consola después del nombre del archivo
    main(*sys.argv[1:])
