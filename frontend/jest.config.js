module.exports = {
    preset: 'jest-preset-angular',
    // jest-preset-angular's own jsdom environment (uses the jsdom devDependency).
    testEnvironment: 'jest-preset-angular/environments/jest-jsdom-env',
    setupFilesAfterEnv: ['<rootDir>/setup-jest.ts'],
    testPathIgnorePatterns: ['<rootDir>/node_modules/', '<rootDir>/dist/'],
    transform: {
      '^.+\\.(ts|js|mjs|html|svg)$': [
        'jest-preset-angular',
        {
          tsconfig: '<rootDir>/tsconfig.spec.json',
          stringifyContentPathRegex: '\\.html$',
        },
      ],
    },
    moduleNameMapper: {
      '@app/(.*)': '<rootDir>/src/app/$1',
      '@assets/(.*)': '<rootDir>/src/assets/$1',
      '@environments/(.*)': '<rootDir>/src/environments/$1',
    },
  };