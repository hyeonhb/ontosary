// Reviewer-only observation, copied into the pinned checkout's packages/excalidraw/tests/.
import { act, fireEvent, render, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { COLOR_PALETTE } from "@excalidraw/common";
import { Excalidraw } from "../index";
import { useColorTopPicksDnD } from "../components/ColorPicker/colorTopPicksDnD";
import type { ExcalidrawImperativeAPI } from "../types";

function mountPoint() {
  const frame = document.body.appendChild(document.createElement("iframe"));
  const doc = frame.contentDocument!;
  const container = doc.body.appendChild(doc.createElement("div"));
  return { frame, doc, container };
}

it("reorders two color picks with pointer events in the editor window", async () => {
  const { frame, doc, container } = mountPoint();
  const picks = ["#000000", "#ffffff"];
  const onChange = vi.fn();
  function Strip() {
    const drag = useColorTopPicksDnD({
      enabled: true,
      picks,
      onPicksChange: onChange,
    });
    return (
      <div ref={drag.setStripEl}>
        {picks.map((color, index) => (
          <button
            key={color}
            data-top-pick-index={index}
            onPointerDown={(e) => drag.startPickDrag(e, index, color)}
          />
        ))}
      </div>
    );
  }
  const ui = render(<Strip />, { container, baseElement: doc.body });
  try {
    const strip = container.firstElementChild!;
    const [first, second] = Array.from(strip.children);
    // JSDOM does not lay out elements. Give the two hit targets distinct rects.
    for (const [element, left, width] of [
      [strip, 0, 50],
      [first, 0, 20],
      [second, 30, 20],
    ] as const) {
      vi.spyOn(element, "getBoundingClientRect").mockReturnValue(
        new DOMRect(left, 0, width, 20)
      );
    }
    const win = frame.contentWindow!;
    let clock = 100;
    vi.spyOn(win.performance, "now").mockImplementation(() => clock);
    const pointer = (target: EventTarget, type: string, x: number) => {
      const event = doc.createEvent("MouseEvent");
      event.initMouseEvent(
        type,
        true,
        true,
        win,
        0,
        x,
        10,
        x,
        10,
        false,
        false,
        false,
        false,
        0,
        null
      );
      Object.defineProperty(event, "pointerId", { value: 7 });
      act(() => {
        target.dispatchEvent(event);
      });
    };
    pointer(first, "pointerdown", 10);
    clock += 500;
    pointer(win, "pointermove", 40);
    const ghost = ".excalidraw-top-picks-dnd-ghost";
    const ownerGhost = !!doc.querySelector(ghost);
    const mainGhost = !!document.querySelector(ghost);
    pointer(win, "pointerup", 40);
    const actual = {
      ownerGhost,
      mainGhost,
      changes: onChange.mock.calls.map((call) => call[0]),
    };
    console.log("OBS " + JSON.stringify({ path: "drag", actual }));
    expect(actual).toEqual({
      ownerGhost: true,
      mainGhost: false,
      changes: [[picks[1], picks[0]]],
    });
  } finally {
    ui.unmount();
    frame.remove();
  }
});

it("routes the next palette key to the editor that opened the picker", async () => {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    }
  );
  const { frame, doc, container } = mountPoint();
  const win = frame.contentWindow! as Window & typeof globalThis;
  // The same font/canvas shims as the contemporaneous crossDocument suite.
  Object.defineProperty(doc, "fonts", {
    value: {
      load: vi.fn().mockResolvedValue([]),
      check: () => true,
      has: () => true,
      add: vi.fn(),
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    },
  });
  Object.defineProperty(win.HTMLCanvasElement.prototype, "getContext", {
    value: window.HTMLCanvasElement.prototype.getContext,
  });
  Object.defineProperty(win, "ResizeObserver", {
    value: window.ResizeObserver,
  });
  let api: ExcalidrawImperativeAPI;
  const ui = render(
    <Excalidraw
      ownerDocument={doc}
      onExcalidrawAPI={(next) => {
        api = next;
      }}
    />,
    { container, baseElement: doc.body }
  );
  try {
    await waitFor(() => expect(api?.getAppState().isLoading).toBe(false));
    act(() => {
      api.setActiveTool({ type: "rectangle" });
      api.updateScene({
        appState: { currentItemStrokeColor: COLOR_PALETTE.red[4] },
      });
    });
    fireEvent.keyDown(container.querySelector("canvas.interactive")!, {
      key: "s",
    });
    await waitFor(() =>
      expect(doc.querySelector(".color-picker-content")).toBeTruthy()
    );
    expect(api!.getAppState().currentItemStrokeColor).toBe(
      COLOR_PALETTE.red[4]
    );
    const focusedInside = doc
      .querySelector(".color-picker-content")!
      .contains(doc.activeElement);
    fireEvent.keyDown(doc.activeElement!, { key: "s" });
    const actual = {
      focusedInside,
      stroke: api!.getAppState().currentItemStrokeColor,
      tool: api!.getAppState().activeTool.type,
    };
    console.log("OBS " + JSON.stringify({ path: "keys", actual }));
    expect(actual).toEqual({
      focusedInside: true,
      stroke: COLOR_PALETTE.blue[4],
      tool: "rectangle",
    });
  } finally {
    ui.unmount();
    frame.remove();
    vi.unstubAllGlobals();
  }
});
