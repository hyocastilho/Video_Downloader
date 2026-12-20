import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import yt_dlp
from PySide6.QtWidgets import QApplication

import Video_Downloader


class FakeYoutubeDL:
    options_seen = []

    def __init__(self, options):
        self.options = options
        self.options_seen.append(options)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def download(self, urls):
        for hook in self.options.get("postprocessor_hooks", []):
            audio_format = self.options.get("postprocessors", [{}])[0].get(
                "preferredcodec", "mp4"
            )
            filepath = os.path.join(
                os.getcwd(), "Downloads", f"sample.{audio_format}"
            )
            hook({
                "status": "finished",
                "info_dict": {"filepath": filepath},
            })


class VideoDownloaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        FakeYoutubeDL.options_seen.clear()

    def run_worker(self, audio_only, audio_format):
        finished = []
        with tempfile.TemporaryDirectory() as working_directory:
            with patch.object(
                Video_Downloader.os, "getcwd", return_value=working_directory
            ):
                with patch.object(
                    Video_Downloader.yt_dlp, "YoutubeDL", FakeYoutubeDL
                ):
                    worker = Video_Downloader.DownloadWorker(
                        "https://example.test/video",
                        {"title": "sample", "ext": "mp4"},
                        audio_only=audio_only,
                        audio_format=audio_format,
                    )
                    worker.finished.connect(finished.append)
                    worker.run()
        return FakeYoutubeDL.options_seen[-1], finished

    def test_audio_download_extracts_selected_format(self):
        for audio_format in ("mp3", "wav"):
            with self.subTest(audio_format=audio_format):
                options, finished = self.run_worker(True, audio_format)

                self.assertEqual(options["format"], "bestaudio/best")
                self.assertEqual(
                    options["postprocessors"][0]["key"], "FFmpegExtractAudio"
                )
                self.assertEqual(
                    options["postprocessors"][0]["preferredcodec"], audio_format
                )
                self.assertNotIn("merge_output_format", options)
                self.assertEqual(finished, [f"sample.{audio_format}"])

    def test_video_download_keeps_mp4_merge(self):
        options, finished = self.run_worker(False, "mp3")

        self.assertEqual(options["format"], "bestvideo*+bestaudio/best")
        self.assertEqual(options["merge_output_format"], "mp4")
        self.assertNotIn("postprocessors", options)
        self.assertEqual(finished, ["sample.mp4"])

    def test_analysis_error_includes_yt_dlp_reason(self):
        class FailingYoutubeDL:
            def __init__(self, options):
                pass

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def extract_info(self, url, download):
                raise yt_dlp.utils.DownloadError("video indisponível")

        errors = []
        with patch.object(Video_Downloader.yt_dlp, "YoutubeDL", FailingYoutubeDL):
            worker = Video_Downloader.AnalysisWorker("https://example.test/video")
            worker.error.connect(errors.append)
            worker.run()

        self.assertIn("video indisponível", errors[0])

    def test_audio_mode_shows_format_and_updates_download_button(self):
        window = Video_Downloader.MainWindow()

        window.download_type_combo.setCurrentIndex(1)
        self.assertFalse(window.audio_format_label.isHidden())
        self.assertFalse(window.audio_format_combo.isHidden())
        self.assertEqual(window.download_button.text(), "Baixar Áudio")

        window.download_type_combo.setCurrentIndex(0)
        self.assertTrue(window.audio_format_label.isHidden())
        self.assertTrue(window.audio_format_combo.isHidden())
        self.assertEqual(window.download_button.text(), "Baixar Vídeo")
        window.close()

    def test_download_reports_missing_ffmpeg_before_starting_worker(self):
        window = Video_Downloader.MainWindow()
        window.url_entry.setText("https://example.test/video")
        window.video_info = {"title": "sample"}

        with patch.object(Video_Downloader.shutil, "which", return_value=None):
            window.start_download()

        self.assertIn("FFmpeg não encontrado", window.status_bar.currentMessage())
        self.assertIsNone(window.thread)
        window.close()


if __name__ == "__main__":
    unittest.main()
