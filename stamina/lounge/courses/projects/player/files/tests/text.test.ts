import assert from "node:assert/strict";
import test from "node:test";
import { cleanClientId, decodeEntities } from "../src/utils/text.ts";

test("названия Jamendo без HTML-кодов", () => {
  assert.equal(decodeEntities("Bessonn&amp;sa"), "Bessonn&sa");
  assert.equal(decodeEntities("Don&#039;t &quot;stop&quot; &#x41; &lt;3"), "Don't \"stop\" A <3");
  assert.equal(decodeEntities("R&B &unknown; &#0; a&b;"), "R&B &unknown; &#0; a&b;");
});

test("ключ Jamendo: пробелы убираем, лишнее не принимаем", () => {
  assert.equal(cleanClientId("  a1b2 c3d4\n"), "a1b2c3d4");
  for (const bad of ["", "abc", "https://x.y/z", "a&client_id=1"]) assert.equal(cleanClientId(bad), "", bad);
});
