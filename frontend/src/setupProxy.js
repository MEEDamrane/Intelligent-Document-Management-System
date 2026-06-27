const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function (app) {
  const apiTarget = process.env.REACT_APP_API_PROXY_TARGET || 'http://127.0.0.1:8000';

  app.use(
    '/api',
    createProxyMiddleware({
      target: apiTarget,
      changeOrigin: true,
      pathRewrite: { '^/api': '' },
    })
  );
};
