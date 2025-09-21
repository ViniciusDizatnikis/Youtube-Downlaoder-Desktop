import os
import sys
import subprocess
import requests
import zipfile
from pathlib import Path
import platform
import webbrowser

class FFmpegManager:
    """
    Gerencia FFmpeg para processamento de mídia
    
    Funcionalidades:
    Auto-detecção de FFmpeg no sistema
    Download automático para Windows
    Comandos otimizados de combinação
    Fallback para FFmpeg do sistema
    Compatibilidade multiplataforma
    
    Processo de combinação:
    1. Verifica FFmpeg disponível
    2. Detecta formatos de entrada
    3. Escolhe codecs apropriados  
    4. Executa combinação otimizada
    """
    
    @staticmethod
    def get_ffmpeg_path():
        """Retorna o caminho do executável ffmpeg"""
        system = platform.system().lower()


        if getattr(sys, 'frozen', False):
            base_path = Path(sys._MEIPASS)
        else:
            base_path = Path(__file__).parent.parent 

        if system == "windows":
            ffmpeg_path = base_path / "ffmpeg" / "ffmpeg.exe"
        else:
            ffmpeg_path = base_path / "ffmpeg" / "ffmpeg"

        return str(ffmpeg_path)

    @staticmethod
    def is_ffmpeg_available():
        """Verifica se ffmpeg está disponível"""
        ffmpeg_path = FFmpegManager.get_ffmpeg_path()

        if os.path.exists(ffmpeg_path):
            try:
                subprocess.run([ffmpeg_path, "-version"],
                            capture_output=True,
                            check=True,
                            text=True,
                            encoding="utf-8")
                return True
            except:
                pass

        try:
            subprocess.run(["ffmpeg", "-version"],
                        capture_output=True,
                        check=True,
                        text=True,
                        encoding="utf-8")
            return True
        except:
            return False

    
    @staticmethod
    def download_ffmpeg():
        """Baixa ffmpeg automaticamente se não estiver disponível"""
        if FFmpegManager.is_ffmpeg_available():
            return True
            
        try:
            system = platform.system().lower()
            
            if system == "windows":
                success = FFmpegManager._download_ffmpeg_windows()
                if not success:
                    webbrowser.open("https://ffmpeg.org/download.html")
                return success
                
        except Exception as e:
            print(f"Erro ao baixar ffmpeg: {e}")
            print("\n*** SOLUÇÃO MANUAL ***")
            print("Baixe e instale ffmpeg manualmente do site oficial")
            return False
    
    @staticmethod
    def _download_ffmpeg_windows():
        """Baixa ffmpeg para Windows"""
        try:
            urls = [
                "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip",  
                "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
            ]
            
            if getattr(sys, 'frozen', False):
                base_path = Path(sys._MEIPASS)
            else:
                base_path = Path(__file__).parent.parent
                
            ffmpeg_dir = base_path / "ffmpeg"
            ffmpeg_dir.mkdir(exist_ok=True)
            

            for i, url in enumerate(urls):
                try:
                    response = requests.get(url, stream=True, timeout=30)
                    response.raise_for_status()
                    
                    zip_path = ffmpeg_dir / "ffmpeg.zip"
                    total_size = int(response.headers.get('content-length', 0))
                    
                    with open(zip_path, 'wb') as f:
                        downloaded = 0
                        for chunk in response.iter_content(chunk_size=32768): 
                            if chunk:
                                f.write(chunk)
                                downloaded += len(chunk)
                                if total_size > 0:
                                    progress = int((downloaded / total_size) * 100)
                                    print(f"\rProgresso: {progress}%", end='', flush=True)
                    
                    print("\nExtração concluída!")
                    break  
                    
                except Exception as e:
                    print(f"Falha na fonte {i+1}: {e}")
                    if i == len(urls) - 1: 
                        raise Exception("Todas as fontes de ffmpeg falharam")
                    continue
            

            print("Extraindo ffmpeg...")
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                ffmpeg_found = False
                for file in zip_ref.filelist:
                    if file.filename.endswith('ffmpeg.exe') and not ffmpeg_found:
                        zip_ref.extract(file, ffmpeg_dir)
                        
                        # Move para pasta raiz
                        extracted_path = ffmpeg_dir / file.filename
                        final_path = ffmpeg_dir / "ffmpeg.exe"
                        
                        
                        if final_path.exists():
                            final_path.unlink()
                            
                        extracted_path.rename(final_path)
                        ffmpeg_found = True
                        print("FFmpeg extraído com sucesso!")
                        break
                
                if not ffmpeg_found:
                    raise Exception("ffmpeg.exe não encontrado no arquivo baixado")
            
            # Remove zip e pastas temporárias
            zip_path.unlink()
            
            # Limpa pastas vazias
            for item in ffmpeg_dir.iterdir():
                if item.is_dir():
                    import shutil
                    shutil.rmtree(item)
            
            return True
            
        except Exception as e:
            print(f"Erro ao baixar ffmpeg: {e}")
            return False
    
    @staticmethod
    def get_merge_command(video_path, audio_path, output_path):
        """Retorna comando ffmpeg otimizado para combinar áudio e vídeo"""
        ffmpeg_exe = FFmpegManager.get_ffmpeg_path()
        if not os.path.exists(ffmpeg_exe):
            ffmpeg_exe = "ffmpeg"
        
        # Detecta formatos para escolher codec apropriado
        video_ext = Path(video_path).suffix.lower()
        audio_ext = Path(audio_path).suffix.lower()
        
        # Sempre recodifica áudio para AAC (mais compatível)
        # Evita problemas de incompatibilidade entre codecs
        audio_codec = 'aac'
        
        return [
            ffmpeg_exe,
            '-i', video_path,
            '-i', audio_path,
            '-c:v', 'copy',      # Copia vídeo sem recodificar
            '-c:a', audio_codec, # Recodifica áudio para AAC
            '-shortest',         # Para no menor dos dois
            '-y',                # Sobrescreve arquivo
            output_path
        ]

    @staticmethod
    def convert_audio(input_file, output_file, cover_image=None, bitrate="192k"):
        """
        Converte qualquer áudio para MP3 e opcionalmente adiciona capa.
        
        Parâmetros:
        - input_file: caminho do áudio original (.m4a, .webm, etc)
        - output_file: caminho do arquivo final (.mp3)
        - cover_image: caminho da imagem para embutir como capa (opcional)
        - bitrate: taxa de bits do MP3 (ex: "192k", "128k", "320k")
        """
        ffmpeg_exe = FFmpegManager.get_ffmpeg_path()
        if not os.path.exists(ffmpeg_exe):
            ffmpeg_exe = "ffmpeg"  

        cmd = [ffmpeg_exe, '-y', '-i', input_file]

        if cover_image:
            cmd += [
                '-i', cover_image,
                '-map', '0:a',     
                '-map', '1:v',   
                '-c:a', 'libmp3lame',
                '-b:a', bitrate,
                '-c:v', 'mjpeg',
                '-id3v2_version', '3'
            ]
        else:
            cmd += ['-c:a', 'libmp3lame', '-b:a', bitrate]

        cmd += [output_file]

        # Executa o comando ffmpeg
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        if not os.path.exists(output_file):
            raise FileNotFoundError(f"Não foi possível criar o arquivo {output_file}")

        return output_file
