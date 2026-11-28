import js from "@eslint/js"
import { defineConfig } from "eslint/config"
import hooks from "eslint-plugin-react-hooks"
import tseslint from "typescript-eslint"

export default defineConfig([
  { ignores: ["dist"] },
  js.configs.recommended,
  tseslint.configs.strict,
  hooks.configs.flat.recommended,
])
