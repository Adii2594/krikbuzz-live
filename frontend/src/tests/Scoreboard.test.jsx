import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Scoreboard from "../components/Scoreboard";

describe("Scoreboard", () => {
  it("renders score, overs, CRR, crease batters, and last ball", () => {
    const match = {
      id: "demo",
      title: "India vs Australia",
      format: "T20",
      overs_limit: 20,
      team_a: "India",
      team_a_short: "IND",
      team_b: "Australia",
      team_b_short: "AUS",
      status: "live",
      current_innings: 1,
      toss_info: "India won toss",
    };
    const scoreboard = {
      innings_number: 1,
      batting_team: "India",
      bowling_team: "Australia",
      total_runs: 48,
      total_wickets: 2,
      overs_display: "4.3",
      run_rate: 10.67,
      extras_total: 3,
      striker_name: "V. Kohli",
      non_striker_name: "S. Yadav",
      current_bowler: "P. Cummins",
      partnership_runs: 21,
      partnership_balls: 12,
    };
    const lastBall = {
      seq: 27,
      runs: 6,
      extras: 0,
      wickets: 0,
      extra_type: null,
    };

    render(
      <Scoreboard
        match={match}
        scoreboard={scoreboard}
        lastBall={lastBall}
        recentOvers={[{ innings: 1, over_number: 4, runs: 12, wickets: 0, balls: ["1", "4", "6", "1"] }]}
        wsStatus="live"
      />
    );

    expect(screen.getByTestId("scoreboard-score")).toHaveTextContent("48/2");
    expect(screen.getByTestId("scoreboard-overs")).toHaveTextContent("(4.3 ov)");
    expect(screen.getByTestId("scoreboard-crr")).toHaveTextContent("10.67");
    expect(screen.getByText(/V\. Kohli/)).toBeInTheDocument();
    expect(screen.getByText("P. Cummins")).toBeInTheDocument();
    expect(screen.getByText("WS Live")).toBeInTheDocument();
  });
});
