import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AnalysisOptions } from "../AnalysisOptions";

function renderOptions(overrides: Partial<React.ComponentProps<typeof AnalysisOptions>> = {}) {
  const props = {
    asset: "XAUUSD" as const,
    setAsset: vi.fn(),
    customAsset: "",
    setCustomAsset: vi.fn(),
    timeframe: "H1" as const,
    setTimeframe: vi.fn(),
    strategy: "ICT" as const,
    setStrategy: vi.fn(),
    ...overrides,
  };
  render(<AnalysisOptions {...props} />);
  return props;
}

describe("AnalysisOptions", () => {
  it("highlights the currently selected asset", () => {
    renderOptions({ asset: "EURUSD" });
    const eurusdButton = screen.getByRole("button", { name: "EURUSD" });
    expect(eurusdButton.className).toMatch(/border-gold/);
  });

  it("calls setAsset when a different asset is clicked", async () => {
    const user = userEvent.setup();
    const props = renderOptions();
    await user.click(screen.getByRole("button", { name: "GBPUSD" }));
    expect(props.setAsset).toHaveBeenCalledWith("GBPUSD");
  });

  it("shows a custom asset text input only when CUSTOM is selected", () => {
    const { rerender } = render(
      <AnalysisOptions
        asset="XAUUSD"
        setAsset={vi.fn()}
        customAsset=""
        setCustomAsset={vi.fn()}
        timeframe="H1"
        setTimeframe={vi.fn()}
        strategy="ICT"
        setStrategy={vi.fn()}
      />
    );
    expect(screen.queryByPlaceholderText("e.g. USDJPY")).not.toBeInTheDocument();

    rerender(
      <AnalysisOptions
        asset="CUSTOM"
        setAsset={vi.fn()}
        customAsset=""
        setCustomAsset={vi.fn()}
        timeframe="H1"
        setTimeframe={vi.fn()}
        strategy="ICT"
        setStrategy={vi.fn()}
      />
    );
    expect(screen.getByPlaceholderText("e.g. USDJPY")).toBeInTheDocument();
  });

  it("calls setTimeframe when a timeframe pill is clicked", async () => {
    const user = userEvent.setup();
    const props = renderOptions();
    await user.click(screen.getByRole("button", { name: "M15" }));
    expect(props.setTimeframe).toHaveBeenCalledWith("M15");
  });

  it("calls setStrategy when a strategy pill is clicked", async () => {
    const user = userEvent.setup();
    const props = renderOptions();
    await user.click(screen.getByRole("button", { name: "Price Action" }));
    expect(props.setStrategy).toHaveBeenCalledWith("Price Action");
  });
});
