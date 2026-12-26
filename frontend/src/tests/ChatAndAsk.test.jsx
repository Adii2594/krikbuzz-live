import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import ChatPanel from "../components/ChatPanel";
import AskMatchPanel from "../components/AskMatchPanel";
import LeaderboardPanel from "../components/LeaderboardPanel";
import { matchApi } from "../api/client";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ isAuthenticated: true, user: { id: "u1", name: "Fan One", role: "fan" } }),
}));

vi.mock("../api/client", () => ({
  matchApi: {
    sendChat: vi.fn(),
    askMatch: vi.fn(),
  },
}));

describe("Chat, Ask the Match, and Leaderboard", () => {
  it("shows friendly moderation error on HTTP 422 in fan chat", async () => {
    const err = new Error("Blocked");
    err.response = { status: 422 };
    err.userMessage = "Message blocked by moderation: abusive language.";
    matchApi.sendChat.mockRejectedValueOnce(err);

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ChatPanel matchId="demo" messages={[]} />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText(/chat message/i), "bad message");
    await user.click(screen.getByRole("button", { name: /send message/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/moderation/i);
  });

  it("renders grounded answer from AskMatchPanel", async () => {
    matchApi.askMatch.mockResolvedValueOnce({
      question: "Who is the top scorer?",
      answer: "R. Sharma leads with 24 runs off 12 balls.",
      source: "grounded_fallback",
    });

    const user = userEvent.setup();
    render(<AskMatchPanel matchId="demo" />);

    await user.click(screen.getByRole("button", { name: /Who is the top scorer\?/i }));

    await waitFor(() => {
      expect(screen.getByText(/R\. Sharma leads with 24 runs/i)).toBeInTheDocument();
    });
  });

  it("renders leaderboard rankings and points", () => {
    render(
      <LeaderboardPanel
        entries={[
          {
            rank: 1,
            user_id: "u1",
            user_name: "Aarav Mehta",
            total_points: 23,
            correct_predictions: 2,
            scored_predictions: 3,
            total_predictions: 3,
            accuracy_pct: 66.7,
            recent_points: [10, 10, 3],
          },
        ]}
      />
    );
    expect(screen.getByText("Aarav Mehta")).toBeInTheDocument();
    expect(screen.getByText("23")).toBeInTheDocument();
    expect(screen.getByText("66.7%")).toBeInTheDocument();
  });
});
