import { describe, expect, it, vi } from "vitest";
import { useCancelUpload } from "./useCancelUpload";

describe("useCancelUpload", () => {
  it("cancelar sin subida en curso no hace nada", () => {
    expect(() => useCancelUpload().cancel()).not.toThrow();
  });
  it("cancela con el token que entregó la última subida", () => {
    const upload = useCancelUpload();
    const first = { cancel: vi.fn() };
    const second = { cancel: vi.fn() };
    upload.onCancelToken(first);
    upload.onCancelToken(second);
    upload.cancel();
    expect(first.cancel).not.toHaveBeenCalled();
    expect(second.cancel).toHaveBeenCalledOnce();
  });
});
