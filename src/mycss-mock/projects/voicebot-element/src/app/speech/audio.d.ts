/** Sound files are built into the bundle as bytes (angular.json, "loader"), so the element stays one file. */
declare module '*.mp3' {
  const bytes: Uint8Array;
  export default bytes;
}
