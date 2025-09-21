"""
Script para criar executável standalone do Zynload
"""

import os
import subprocess
import sys
import shutil
from pathlib import Path


def create_executable():
    """Cria executável do Zynload com PyInstaller"""
    
    print("🚀 Criando executável do Zynload...")
    
    # Configurações
    app_name = "Zynload"
    main_file = "main.py"
    icon_file = "assets/icons/logo.ico"  # Você precisa converter PNG para ICO
    
    # Comando PyInstaller
    cmd = [
        "pyinstaller",
        "--onefile",                    # Arquivo único
        "--windowed",                   # Sem console
        f"--name={app_name}",
        "--clean",                      # Limpa builds anteriores
        
        # Incluir arquivos necessários
        "--add-data=ui;ui",             # Pasta UI
        "--add-data=assets;assets",     # Pasta Assets
        "--add-data=config;config",     # Pasta Config (se existir)
        
        # Ícone (se existir)
        f"--icon={icon_file}" if os.path.exists(icon_file) else "",
        
        # Arquivo principal
        main_file
    ]
    
    # Remove string vazia se não há ícone
    cmd = [c for c in cmd if c]
    
    try:
        print("📦 Executando PyInstaller...")
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ Executável criado com sucesso!")
        print(f"📂 Arquivo: dist/{app_name}.exe")
        
        # Copia dependências adicionais se necessário
        copy_additional_files()
        
        print("\n🎉 Build completo! Executável pronto para distribuição.")
        print(f"📁 Localização: {os.path.abspath('dist')}")
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao criar executável: {e}")
        print(f"Saída: {e.stdout}")
        print(f"Erro: {e.stderr}")


def copy_additional_files():
    """Copia arquivos adicionais para pasta dist"""
    dist_dir = Path("dist")
    
    # Lista de arquivos/pastas para copiar
    additional_files = [
        "README.md",
        "LICENSE",
        # "ffmpeg.exe"  # Se você incluir ffmpeg manualmente
    ]
    
    for file_path in additional_files:
        if os.path.exists(file_path):
            try:
                if os.path.isfile(file_path):
                    shutil.copy2(file_path, dist_dir)
                else:
                    shutil.copytree(file_path, dist_dir / file_path)
                print(f"✅ Copiado: {file_path}")
            except Exception as e:
                print(f"⚠️ Erro ao copiar {file_path}: {e}")


def install_dependencies():
    """Instala dependências necessárias"""
    dependencies = [
        "pyinstaller",
        "requests",  # Para download do ffmpeg
    ]
    
    for dep in dependencies:
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", dep], 
                          check=True, capture_output=True)
            print(f"✅ {dep} instalado")
        except Exception as e:
            print(f"❌ Erro ao instalar {dep}: {e}")


if __name__ == "__main__":
    print("🔧 Zynload Build Tool")
    print("=" * 30)
    
    # Verifica se está no diretório correto
    if not os.path.exists("main.py"):
        print("❌ Execute este script na pasta raiz do projeto (onde está main.py)")
        sys.exit(1)
    
    # Instala dependências se necessário
    print("📦 Verificando dependências...")
    install_dependencies()
    
    # Cria executável
    create_executable()
