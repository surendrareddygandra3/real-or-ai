/** Save something as a file on the device of the user. */
export function saveFile(content: Blob, name: string): void {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(content);
  link.download = name;
  link.click();
  // Not at once, because some browsers start the download a little later
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
}
