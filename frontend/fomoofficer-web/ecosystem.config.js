module.exports = {
  apps: [
    {
      name: 'frontend',
      script: 'npm',
      args: 'start',
      cwd: '/home/ubuntu/fomoofficer-web',
      exec_mode: 'fork',
      interpreter: '/bin/bash', // ✅ Belangrijk!
      watch: false,
      env: {
        NODE_ENV: 'production',
        PORT: 3000,
      },
    },
  ],
};
