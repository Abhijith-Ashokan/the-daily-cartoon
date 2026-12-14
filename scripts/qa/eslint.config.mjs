import tseslint from 'typescript-eslint';

export default [
  ...tseslint.configs.recommended,
  {
    files: ['src/fixtures.ts'],
    // Metro must see literal require calls for local assets.
    rules: { '@typescript-eslint/no-require-imports': 'off' },
  },
];
