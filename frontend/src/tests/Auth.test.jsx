import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import LoginPage from "../pages/LoginPage";
import { ToastProvider } from "../context/ToastContext";

const mockLogin = vi.fn();

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    login: mockLogin,
    signup: vi.fn(),
    user: null,
    isAuthenticated: false,
    isAdmin: false,
  }),
}));

describe("LoginPage", () => {
  it("validates empty submit and calls login on valid submit", async () => {
    mockLogin.mockResolvedValueOnce({ name: "Fan User", role: "fan" });
    const user = userEvent.setup();

    render(
      <MemoryRouter>
        <ToastProvider>
          <LoginPage />
        </ToastProvider>
      </MemoryRouter>
    );

    await user.click(screen.getByRole("button", { name: /log in/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(/enter both email and password/i);

    await user.type(screen.getByLabelText(/email/i), "fan@krikbuzz.live");
    await user.type(screen.getByLabelText(/password/i), "FanPass123!");
    await user.click(screen.getByRole("button", { name: /log in/i }));

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith("fan@krikbuzz.live", "FanPass123!");
    });
  });
});
