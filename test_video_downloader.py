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
    urls_seen = []

    def __init__(self, options):
        self.options = options
        self.options_seen.append(options)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def download(self, urls):
        self.urls_seen.append(urls)
        for hook in self.options.get("postprocessor_hooks", []):
            audio_format = self.options.get("postprocessors", [{}])[0].get(
                "preferredcodec",
                "m4a" if self.options.get("format") == "bestaudio/best" else "mp4",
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
        FakeYoutubeDL.urls_seen.clear()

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

    def test_best_audio_download_does_not_require_conversion(self):
        options, finished = self.run_worker(True, "best")

        self.assertEqual(options["format"], "bestaudio/best")
        self.assertNotIn("postprocessors", options)
        self.assertEqual(finished, ["sample.m4a"])

    def test_download_progress_hook_observes_cancellation(self):
        worker = Video_Downloader.DownloadWorker(
            "https://example.test/video", {"title": "sample"}
        )
        worker.cancel()

        with self.assertRaises(yt_dlp.utils.DownloadCancelled):
            worker.progress_hook({"status": "downloading"})

    def test_download_surfaces_unexpected_errors(self):
        class FailingYoutubeDL(FakeYoutubeDL):
            def download(self, urls):
                raise RuntimeError("falha inesperada no download")

        errors = []
        with tempfile.TemporaryDirectory() as working_directory:
            with patch.object(
                Video_Downloader.os, "getcwd", return_value=working_directory
            ):
                with patch.object(
                    Video_Downloader.yt_dlp, "YoutubeDL", FailingYoutubeDL
                ):
                    worker = Video_Downloader.DownloadWorker(
                        "https://example.test/video", {"title": "sample"}
                    )
                    worker.error.connect(errors.append)
                    worker.run()

        self.assertIn("falha inesperada no download", errors[0])

    def test_video_download_keeps_mp4_merge(self):
        options, finished = self.run_worker(False, "mp3")

        self.assertEqual(options["format"], "bestvideo*+bestaudio/best")
        self.assertEqual(options["merge_output_format"], "mp4")
        self.assertNotIn("postprocessors", options)
        self.assertEqual(finished, ["sample.mp4"])

    def test_youtube_mix_url_is_reduced_to_single_video(self):
        url = (
            "https://www.youtube.com/watch?v=cIUJILjBeig"
            "&list=RDcIUJILjBeig&start_radio=1"
        )
        worker = Video_Downloader.AnalysisWorker(url)

        self.assertEqual(
            worker.url, "https://www.youtube.com/watch?v=cIUJILjBeig"
        )

        short_url_worker = Video_Downloader.DownloadWorker(
            "https://youtu.be/cIUJILjBeig?list=RDcIUJILjBeig",
            {"title": "sample"},
        )
        self.assertEqual(
            short_url_worker.url, "https://www.youtube.com/watch?v=cIUJILjBeig"
        )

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

    def test_analysis_limits_playlist_and_network_wait(self):
        options_seen = []
        urls_seen = []

        class SuccessfulYoutubeDL:
            def __init__(self, options):
                options_seen.append(options)

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def extract_info(self, url, download):
                urls_seen.append(url)
                return {"title": "sample"}

        results = []
        with patch.object(Video_Downloader.yt_dlp, "YoutubeDL", SuccessfulYoutubeDL):
            with patch.object(
                Video_Downloader.shutil,
                "which",
                side_effect=lambda runtime: (
                    "C:\\Program Files\\nodejs\\node.exe"
                    if runtime == "node"
                    else None
                ),
            ):
                worker = Video_Downloader.AnalysisWorker(
                    "https://example.test/video"
                )
                worker.finished.connect(results.append)
                worker.run()

        self.assertEqual(results, [{"title": "sample"}])
        self.assertEqual(urls_seen, ["https://example.test/video"])
        self.assertTrue(options_seen[0]["noplaylist"])
        self.assertEqual(options_seen[0]["socket_timeout"], 15)
        self.assertEqual(options_seen[0]["extractor_retries"], 1)
        self.assertEqual(
            options_seen[0]["js_runtimes"],
            {"node": {"path": "C:\\Program Files\\nodejs\\node.exe"}},
        )

    def test_analysis_surfaces_unexpected_errors(self):
        class FailingYoutubeDL:
            def __init__(self, options):
                pass

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def extract_info(self, url, download):
                raise RuntimeError("falha inesperada")

        errors = []
        with patch.object(Video_Downloader.yt_dlp, "YoutubeDL", FailingYoutubeDL):
            worker = Video_Downloader.AnalysisWorker("https://example.test/video")
            worker.error.connect(errors.append)
            worker.run()

        self.assertIn("falha inesperada", errors[0])

    def test_cancelled_analysis_does_not_start_yt_dlp(self):
        worker = Video_Downloader.AnalysisWorker("https://example.test/video")
        worker.cancel()
        cancelled = []
        worker.cancelled.connect(lambda: cancelled.append(True))

        with patch.object(
            Video_Downloader.yt_dlp,
            "YoutubeDL",
            side_effect=AssertionError("yt-dlp should not be started"),
        ):
            worker.run()

        self.assertEqual(cancelled, [True])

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

    def test_best_audio_can_start_without_ffmpeg(self):
        window = Video_Downloader.MainWindow()
        window.url_entry.setText("https://example.test/video")
        window.video_info = {"title": "sample"}
        window.download_type_combo.setCurrentIndex(1)
        window.audio_format_combo.setCurrentIndex(0)

        with patch.object(Video_Downloader.shutil, "which", return_value=None):
            with patch.object(Video_Downloader.DownloadWorker, "run"):
                window.start_download()
                self.assertIsNotNone(window.thread)
                self.assertNotIn(
                    "FFmpeg não encontrado",
                    window.status_bar.currentMessage(),
                )
                window.thread.quit()
                window.thread.wait()

        window.cleanup_thread()
        window.close()


if __name__ == "__main__":
    unittest.main()
