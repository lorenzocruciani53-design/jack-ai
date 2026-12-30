// Rimpicciolisce una foto fuori dalla pagina (chat-invio.js, alleggerisci): quelle dei telefoni nuovi hanno decine di milioni
// di punti, e leggerle nella pagina la bloccava per qualche istante ognuna. Risponde {n, blob}, senza blob se non ci riesce.
onmessage = async ({ data: { n, file, lato, qualita } }) => {
  try {
    const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scala = Math.min(1, lato / Math.max(bitmap.width, bitmap.height));
    const tela = new OffscreenCanvas(Math.round(bitmap.width * scala), Math.round(bitmap.height * scala));
    const penna = tela.getContext("2d");
    penna.fillStyle = "#fff";
    penna.fillRect(0, 0, tela.width, tela.height);
    penna.drawImage(bitmap, 0, 0, tela.width, tela.height);
    bitmap.close();
    postMessage({ n, blob: await tela.convertToBlob({ type: "image/jpeg", quality: qualita }) });
  } catch {
    postMessage({ n });
  }
};
