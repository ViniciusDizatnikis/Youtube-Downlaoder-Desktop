class VideoStreamExtractor:

    @staticmethod
    def get_all_streams(video_info):
        """
        Extrai todos os streams de áudio e vídeo disponíveis.
        """
        try:
            if not video_info or not video_info.get("yt_object"):
                return {"video_only": [], "audio_only": []}

            info = video_info["yt_object"]
            formats = info.get('formats', [])

            streams_dict = {"video_only": [], "audio_only": []}

            for fmt in formats:
                filesize = fmt.get('filesize')
                # Pula se o tamanho for None ou menor ou igual a zero.
                if not isinstance(filesize, int) or filesize <= 0:
                    continue
                
                lang = fmt.get('language')
                acodec = fmt.get('acodec', 'none')
                vcodec = fmt.get('vcodec', 'none')

                if acodec == 'none' and vcodec == 'none':
                    continue

                if acodec != 'none' and vcodec == 'none':
                    stream_data = VideoStreamExtractor._extract_audio_data(fmt)
                    stream_mp3 = VideoStreamExtractor._extract_audio_data(fmt, "mp3")
                    if stream_data and stream_mp3:
                        streams_dict["audio_only"].append(stream_data)
                        streams_dict["audio_only"].append(stream_mp3)


                elif vcodec != 'none' and acodec == 'none':
                    stream_data = VideoStreamExtractor._extract_video_data(fmt)
                    if stream_data:
                        streams_dict["video_only"].append(stream_data)

                elif acodec != 'none' and vcodec != 'none':
                    audio_data = VideoStreamExtractor._extract_audio_data(fmt)
                    if audio_data:
                        audio_data["is_combined"] = True
                        streams_dict["audio_only"].append(audio_data)

                    video_data = VideoStreamExtractor._extract_video_data(fmt)
                    if video_data:
                        video_data["is_combined"] = True
                        streams_dict["video_only"].append(video_data)

            # 🔧 filtro de áudio: prioridade pt-BR
            if streams_dict["audio_only"]:
                ptbr_audio = [s for s in streams_dict["audio_only"] if s.get("language") == "pt-BR"]

                if ptbr_audio:
                    streams_dict["audio_only"] = ptbr_audio

            # ordena áudio e vídeo
            streams_dict["audio_only"].sort(key=VideoStreamExtractor._audio_sort_key)
            streams_dict["video_only"].sort(key=VideoStreamExtractor._video_sort_key)

            return streams_dict

        except Exception as e:
            print(f"Erro ao extrair streams: {e}")
            return {"video_only": [], "audio_only": []}

    @staticmethod
    def _audio_sort_key(stream):
        # prioridade: MP3 = 0, outros = 1
        type_audio = stream.get('convert_to', '').lower()
        priority = 0 if type_audio == 'mp3' else 1

        abr = 0.0
        if stream.get('abr'):
            try:
                abr = int(str(stream['abr']).replace('kbps', ''))
            except:
                abr = 0.0

        return (priority, -abr)

    @staticmethod
    def _video_sort_key(stream):
        """ Ordena streams de vídeo (prioridade: MP4 > outros, maior resolução primeiro) """
        ext = stream.get('ext', '').lower()
        height = stream.get('res', '0p')
        try:
            height_num = int(height.replace('p', ''))
        except:
            height_num = 0

        ext_priority = 0 if ext == 'mp4' else 1
        return (ext_priority, -height_num)


    @staticmethod
    def _extract_audio_data(fmt, type_audio=None):
        """ Extrai informações de um stream de áudio """
        try:
            if type_audio:
                return {
                "format_id": fmt.get('format_id'),
                "itag": fmt.get('format_id'),
                "mime_type": "mp3",
                "type": "audio_only",
                "abr": f"{int(fmt.get('abr', 0))}kbps" if fmt.get('abr') else None,
                "filesize": fmt.get('filesize') or fmt.get('filesize_approx', 0),
                "ext": '',
                "language": fmt.get('language', ''),
                "acodec": fmt.get('acodec'),
                "convert_to": type_audio,
                "url": fmt.get('url', '')
            }
            else:
                return {
                    "format_id": fmt.get('format_id'),
                    "itag": fmt.get('format_id'),
                    "mime_type": f"audio/{fmt.get('ext', 'unknown')}",
                    "type": "audio_only",
                    "abr": f"{int(fmt.get('abr', 0))}kbps" if fmt.get('abr') else None,
                    "filesize": fmt.get('filesize') or fmt.get('filesize_approx', 0),
                    "ext": fmt.get('ext'),
                    "language": fmt.get('language', ''),
                    "acodec": fmt.get('acodec'),
                    "convert_to": "",
                    "url": fmt.get('url', '')
                }
        except Exception as e:
            print(f"Erro ao extrair dados de áudio: {e}")
            return None

    @staticmethod
    def _extract_video_data(fmt):
        """ Extrai informações de um stream de vídeo """
        try:
            return {
                "format_id": fmt.get('format_id'),
                "itag": fmt.get('format_id'),
                "mime_type": f"video/{fmt.get('ext', 'unknown')}",
                "type": "video_only",
                "res": f"{fmt.get('height', 0)}p" if fmt.get('height') else None,
                "fps": fmt.get('fps'),
                "filesize": fmt.get('filesize') or fmt.get('filesize_approx', 0),
                "ext": fmt.get('ext'),
                "vcodec": fmt.get('vcodec'),
                "url": fmt.get('url', '')
            }
        except Exception as e:
            print(f"Erro ao extrair dados de vídeo: {e}")
            return None