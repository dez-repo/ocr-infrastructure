'use strict';

// Cliente HTTP do worker de OCR (ocr-processor). `fetch` é injetável para
// manter a função testável sem rede real.
export const OcrService = (dependencies) => {
  const {
    env: {
      app: { ocrProcessorUrl },
    },
    fetch = globalThis.fetch,
  } = dependencies;

  const process = async ({ imageBase64, rotation = 0 }) => {
    const response = await fetch(`${ocrProcessorUrl}/ocr`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ image_base64: imageBase64, rotation }),
    });

    const failed = !response.ok;
    if (failed) {
      const detail = await response.text();
      throw new Error(`ocr-processor ${response.status}: ${detail}`);
    }

    return response.json();
  };

  return { process };
};
