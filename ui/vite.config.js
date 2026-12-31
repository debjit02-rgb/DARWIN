export default {
  build: {
    assetsInlineLimit: 500000,
    modulePreload: false,
    rollupOptions: { output: { inlineDynamicImports: true } },
  },
};
