import { describe, expect, it } from "vitest";
import { nextTick, reactive } from "vue";
import { clearErrorsOnEdit, errorKeysOf } from "./useFieldError";

describe("errorKeysOf", () => {
  it("encuentra el error del campo con o sin prefijo", () => {
    const errors = { "upload.name": "a", "edit.tags.0": "b", title: "c", "upload.note": "d" };
    expect(errorKeysOf(errors, "name")).toEqual(["upload.name"]);
    expect(errorKeysOf(errors, "tags")).toEqual(["edit.tags.0"]);
    expect(errorKeysOf(errors, "title")).toEqual(["title"]);
  });
});

describe("clearErrorsOnEdit", () => {
  function fakeForm() {
    const state = reactive({ title: "", content: "", errors: { title: "Obligatorio", content: "Largo" } as Record<string, string> });
    return {
      state,
      data: () => ({ title: state.title, content: state.content }),
      get errors() {
        return state.errors;
      },
      clearErrors: (...fields: string[]) => fields.forEach((f) => delete state.errors[f]),
    };
  }

  it("borra solo el error del campo editado", async () => {
    const form = fakeForm();
    clearErrorsOnEdit(form as never);
    form.state.title = "Hola";
    await nextTick();
    expect(form.state.errors).toEqual({ content: "Largo" });
    form.state.content = "x";
    await nextTick();
    expect(form.state.errors).toEqual({});
  });
});
