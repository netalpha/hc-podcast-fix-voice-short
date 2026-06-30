# NotebookLM PDF Watermark Removal

Use this reference after downloading the raw NotebookLM slide PDF and before exporting slide images.

Official helper site:

- https://www.notebooklmwatermark.com/

Required behavior:

- Use the site to remove the small NotebookLM watermark in the lower-right corner of slide PDFs.
- Treat the downloaded NotebookLM PDF as the only deck artifact. Do not download or keep PPTX files.
- Save the original downloaded PDF as `notebooklm_slides_raw.pdf`.
- Save the watermark-free PDF as `<safe_topic>_assets/slides.pdf`.
- Use the watermark-free PDF as the source for slide images and contact sheet generation.

Suggested browser workflow:

1. Open `https://www.notebooklmwatermark.com/`.
2. Upload or drag in `<output_dir>/notebooklm_slides_raw.pdf`.
3. Wait for the browser-side processing to finish.
4. Download the cleaned PDF.
5. Move/rename it to `<output_dir>/<safe_topic>_assets/slides.pdf`.

Verification:

- Render or inspect the cleaned PDF before continuing.
- Confirm the lower-right NotebookLM watermark is gone from representative slides.
- If the site cannot be reached or does not return a cleaned PDF, stop and report the raw PDF path. Do not continue with watermarked slide images.
