import { render, screen, fireEvent } from "@testing-library/react";
import { SearchBar } from "./SearchBar";

it("submits trimmed query on enter", () => {
  const onSubmit = vi.fn();
  render(<SearchBar value="OpenClaw" onChange={() => {}} onSubmit={onSubmit} />);
  fireEvent.keyDown(screen.getByRole("textbox"), { key: "Enter" });
  expect(onSubmit).toHaveBeenCalledWith("OpenClaw");
});
