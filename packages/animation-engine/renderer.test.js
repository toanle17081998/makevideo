import { describe, expect, it } from "vitest";
import { captionAt, coverRect, drawBackdrop, samplePose } from "./renderer.js";

const scene = { action: "wave", duration: 5, speed: 1, intensity: 1, audioDuration: 1 };

describe("deterministic animation", () => {
  it("is independent of sampling history", () => {
    const a = samplePose(scene, 0.5, Array(50).fill(0.8));
    samplePose(scene, 4);
    expect(samplePose(scene, 0.5, Array(50).fill(0.8))).toEqual(a);
  });
  it("closes the mouth exactly when audio ends", () => {
    expect(samplePose(scene, 0.98, Array(200).fill(1)).mouth).toBe(1);
    expect(samplePose(scene, 1, Array(200).fill(1)).mouth).toBe(0);
    expect(samplePose(scene, 4, Array(200).fill(1)).mouth).toBe(0);
  });
  it("blinks and moves an arm, not a static slideshow", () => {
    expect(samplePose(scene, 3.55).blink).toBe(true);
    expect(samplePose(scene, 3.7).blink).toBe(false);
    expect(samplePose(scene, 0).arm).not.toBe(samplePose(scene, 0.2).arm);
  });
  it("uses half-open caption intervals", () => {
    const cues = [{ start: 0, end: 1, text: "Xin chào" }, { start: 1, end: 2, text: "Bạn" }];
    expect(captionAt(cues, 1)).toBe("Bạn");
    expect(captionAt(cues, 2)).toBe("");
  });
});

describe("shared background renderer", () => {
  it("covers the frame without stretching an image", () => {
    expect(coverRect(1920, 1080, 1080, 1920)).toEqual({
      x: (1080 - 1920 * (1920 / 1080)) / 2, y: 0,
      width: 1920 * (1920 / 1080), height: 1920,
    });
    expect(coverRect(1080, 1920, 1920, 1080).width).toBe(1920);
  });

  it("draws deterministically and clears the previous scene when using a template", () => {
    const operations = [];
    const context = {
      clearRect: (...args) => operations.push(["clear", ...args]),
      drawImage: (...args) => operations.push(["draw", ...args]),
    };
    const canvas = { width: 1080, height: 1920, getContext: () => context };
    const image = { naturalWidth: 1080, naturalHeight: 1920 };
    drawBackdrop(canvas, image);
    const first = [...operations];
    operations.length = 0;
    drawBackdrop(canvas, image);
    expect(operations).toEqual(first);
    operations.length = 0;
    drawBackdrop(canvas, null);
    expect(operations).toEqual([["clear", 0, 0, 1080, 1920]]);
  });
});
