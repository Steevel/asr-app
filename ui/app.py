import queue
import tempfile
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from services.media import extract_audio_to_wav
from services.transcription import transcribe_audio
from services.export import save_text, save_srt


ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


SUPPORTED_FILES = [
    ("Audio and video", "*.wav *.mp3 *.m4a *.aac *.flac *.ogg *.mp4 *.mkv *.mov *.webm"),
    ("All files", "*.*"),
]


class TranscriberApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Local Transcriber")
        self.geometry("900x650")
        self.minsize(700, 500)

        self.selected_file = None
        self.transcription_result = None
        self.transcription_text = ""

        self.events = queue.Queue()
        self.is_processing = False

        self._build_ui()
        self.after(100, self._process_events)

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Header
        self.title_label = ctk.CTkLabel(
            self,
            text="Local Transcriber",
            font=ctk.CTkFont(size=26, weight="bold"),
        )
        self.title_label.grid(
            row=0, column=0, padx=20, pady=(20, 5)
        )

        self.subtitle_label = ctk.CTkLabel(
            self,
            text="Offline speech-to-text using Cactus Whistle",
            text_color="gray",
        )
        self.subtitle_label.grid(
            row=1, column=0, padx=20, pady=(0, 20)
        )

        # File selection
        self.file_frame = ctk.CTkFrame(self)
        self.file_frame.grid(
            row=2,
            column=0,
            padx=20,
            pady=10,
            sticky="ew",
        )
        self.file_frame.grid_columnconfigure(0, weight=1)

        self.file_label = ctk.CTkLabel(
            self.file_frame,
            text="No file selected",
            anchor="w",
        )
        self.file_label.grid(
            row=0, column=0, padx=15, pady=15, sticky="ew"
        )

        self.browse_button = ctk.CTkButton(
            self.file_frame,
            text="Choose File",
            command=self._choose_file,
            width=130,
        )
        self.browse_button.grid(
            row=0, column=1, padx=15, pady=15
        )

        # Transcript area
        self.transcript_box = ctk.CTkTextbox(
            self,
            wrap="word",
            font=ctk.CTkFont(size=14),
        )
        self.transcript_box.grid(
            row=3,
            column=0,
            padx=20,
            pady=10,
            sticky="nsew",
        )

        self.transcript_box.insert(
            "1.0",
            "Your transcript will appear here.",
        )
        self.transcript_box.configure(state="disabled")

        # Status and progress
        self.status_label = ctk.CTkLabel(
            self,
            text="Ready",
            anchor="w",
        )
        self.status_label.grid(
            row=4, column=0, padx=20, pady=(10, 0), sticky="ew"
        )

        self.progress = ctk.CTkProgressBar(self)
        self.progress.grid(
            row=5,
            column=0,
            padx=20,
            pady=10,
            sticky="ew",
        )
        self.progress.set(0)

        # Action buttons
        self.action_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.action_frame.grid(
            row=6,
            column=0,
            padx=20,
            pady=(5, 20),
            sticky="ew",
        )

        self.action_frame.grid_columnconfigure(
            (0, 1, 2), weight=1
        )

        self.transcribe_button = ctk.CTkButton(
            self.action_frame,
            text="Transcribe",
            command=self._start_transcription,
        )
        self.transcribe_button.grid(
            row=0, column=0, padx=5, sticky="ew"
        )

        self.save_txt_button = ctk.CTkButton(
            self.action_frame,
            text="Save TXT",
            command=self._save_txt,
            state="disabled",
        )
        self.save_txt_button.grid(
            row=0, column=1, padx=5, sticky="ew"
        )

        self.save_srt_button = ctk.CTkButton(
            self.action_frame,
            text="Save SRT",
            command=self._save_srt,
            state="disabled",
        )
        self.save_srt_button.grid(
            row=0, column=2, padx=5, sticky="ew"
        )

    def _choose_file(self):
        if self.is_processing:
            return

        path = filedialog.askopenfilename(
            title="Select audio or video",
            filetypes=SUPPORTED_FILES,
        )

        if not path:
            return

        self.selected_file = path
        self.transcription_result = None
        self.transcription_text = ""

        self.file_label.configure(
            text=Path(path).name
        )

        self._set_transcript(
            "File selected. Click Transcribe to begin."
        )

        self.save_txt_button.configure(state="disabled")
        self.save_srt_button.configure(state="disabled")

        self.status_label.configure(text="Ready")

    def _start_transcription(self):
        if self.is_processing:
            return

        if not self.selected_file:
            messagebox.showwarning(
                "No file selected",
                "Please select an audio or video file first.",
            )
            return

        self.is_processing = True

        self.transcribe_button.configure(state="disabled")
        self.browse_button.configure(state="disabled")

        self.save_txt_button.configure(state="disabled")
        self.save_srt_button.configure(state="disabled")

        self.progress.configure(mode="indeterminate")
        self.progress.start()

        self.status_label.configure(
            text="Preparing audio..."
        )

        self._set_transcript(
            "Processing your recording. Please wait..."
        )

        worker = threading.Thread(
            target=self._transcription_worker,
            args=(self.selected_file,),
            daemon=True,
        )

        worker.start()

    def _transcription_worker(self, input_path):
        """
        Background worker.

        Never update Tkinter widgets directly from this thread.
        Send results to the main thread through the queue.
        """

        try:
            self.events.put(("status", "Extracting audio..."))

            with tempfile.TemporaryDirectory(
                prefix="local_transcriber_"
            ) as temp_dir:

                wav_path = str(
                    Path(temp_dir) / "audio.wav"
                )

                extract_audio_to_wav(
                    input_path,
                    wav_path,
                )

                self.events.put(
                    ("status", "Transcribing with Cactus Whistle...")
                )

                result = transcribe_audio(wav_path)

            self.events.put(
                ("success", result)
            )

        except Exception as exc:
            self.events.put(
                ("error", str(exc))
            )

    def _process_events(self):
        """
        Runs on the Tkinter main thread.
        """

        try:
            while True:
                event, payload = self.events.get_nowait()

                if event == "status":
                    self.status_label.configure(
                        text=payload
                    )

                elif event == "success":
                    self._on_transcription_success(payload)

                elif event == "error":
                    self._on_transcription_error(payload)

        except queue.Empty:
            pass

        self.after(100, self._process_events)

    def _on_transcription_success(self, result):
        self._finish_processing()

        self.transcription_result = result
        self.transcription_text = result.get("text", "").strip()

        self._set_transcript(self.transcription_text)

        language = result.get("language") or "Unknown"

        self.status_label.configure(
            text=(
                f"Completed | Language: {language} | "
                f"TTFT: {result.get('ttft_ms', 'N/A')} ms"
            )
        )

        self.save_txt_button.configure(state="normal")

        words = result.get("words", [])

        if words:
            self.save_srt_button.configure(state="normal")

        messagebox.showinfo(
            "Transcription complete",
            "Your transcription has completed successfully.",
        )

    def _on_transcription_error(self, error):
        self._finish_processing()

        self.status_label.configure(
            text="Transcription failed"
        )

        self._set_transcript(
            "An error occurred while processing the file.\n\n"
            f"{error}"
        )

        messagebox.showerror(
            "Transcription error",
            str(error),
        )

    def _finish_processing(self):
        self.is_processing = False

        self.progress.stop()
        self.progress.configure(mode="determinate")
        self.progress.set(0)

        self.transcribe_button.configure(state="normal")
        self.browse_button.configure(state="normal")

    def _set_transcript(self, text):
        self.transcript_box.configure(state="normal")
        self.transcript_box.delete("1.0", "end")
        self.transcript_box.insert("1.0", text)
        self.transcript_box.configure(state="disabled")

    def _save_txt(self):
        if not self.transcription_text:
            return

        output_path = filedialog.asksaveasfilename(
            title="Save transcript",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
        )

        if not output_path:
            return

        try:
            save_text(
                self.transcription_text,
                output_path,
            )

            messagebox.showinfo(
                "Saved",
                f"Transcript saved to:\n{output_path}",
            )

        except Exception as exc:
            messagebox.showerror(
                "Save error",
                str(exc),
            )

    def _save_srt(self):
        if not self.transcription_result:
            return

        words = self.transcription_result.get("words", [])

        if not words:
            messagebox.showwarning(
                "Timestamps unavailable",
                "This transcription does not contain word timestamps.",
            )
            return

        output_path = filedialog.asksaveasfilename(
            title="Save subtitles",
            defaultextension=".srt",
            filetypes=[("SubRip subtitles", "*.srt")],
        )

        if not output_path:
            return

        try:
            save_srt(words, output_path)

            messagebox.showinfo(
                "Saved",
                f"Subtitles saved to:\n{output_path}",
            )

        except Exception as exc:
            messagebox.showerror(
                "Save error",
                str(exc),
            )