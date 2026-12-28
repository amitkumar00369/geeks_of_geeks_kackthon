import { test, expect } from "vitest";
import { money } from "./api";
test("displays minor units", () => expect(money(75001)).toContain("750.01"));
test("Indian grouping", () => expect(money(12345600)).toContain("1,23,456"));
