import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import PredictionPanel from "../components/PredictionPanel";
import { ToastProvider } from "../context/ToastContext";
import { matchApi } from "../api/client";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    isAuthenticated: true,
    user: { id: "u1", name: "Fan One", role: "fan" },
  }),
}));

vi.mock("../api/client", () => ({
  matchApi: {
    predictions: vi.fn(),
    submitPrediction: vi.fn(),
  },
}));

describe("PredictionPanel", () => {
  it("loads open over and submits selected bucket prediction", async () => {
    matchApi.predictions.mockResolvedValue({
      match_id: "demo",
      current_innings: 1,
      open_over_number: 2,
      is_open: true,
      total_points: 10,
      predictions: [],
    });
    matchApi.submitPrediction.mockResolvedValueOnce({ id: "p1", bucket: "11+" });

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ToastProvider>
          <PredictionPanel matchId="demo" />
        </ToastProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Predict Innings 1, Over 2/i)).toBeInTheDocument();
    await user.click(screen.getByText("11+ Runs"));
    await user.click(screen.getByRole("button", { name: /Submit Prediction \(11\+\)/i }));

    await waitFor(() => {
      expect(matchApi.submitPrediction).toHaveBeenCalledWith("demo", {
        innings: 1,
        over_number: 2,
        bucket: "11+",
      });
    });
  });
});
