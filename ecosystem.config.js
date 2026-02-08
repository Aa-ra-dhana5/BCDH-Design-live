module.exports = {
  apps: [{
    name: 'bryzant-cms',
    script: './start.sh',
    cwd: '/home/bryzant/bryzant-cms',
    interpreter: '/bin/bash',
    env: {
      FLASK_PORT: '5050'
    },
    max_restarts: 10,
    restart_delay: 5000,
    autorestart: true
  }]
};
