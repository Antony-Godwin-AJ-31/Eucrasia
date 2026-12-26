const { spawn } = require('child_process');
const path = require('path');
const net = require('net');

function checkPortAvailable(port) {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.once('error', () => resolve(false));
    server.once('listening', () => {
      server.close(() => resolve(true));
    });
    server.listen(port, '0.0.0.0');
  });
}

async function start() {
  const preferredPort = parseInt(process.env.PORT || '3000', 10);
  const isAvailable = await checkPortAvailable(preferredPort);
  const selectedPort = isAvailable ? preferredPort : 3001;

  const nextBin = path.join(__dirname, 'node_modules', '.bin', process.platform === 'win32' ? 'next.cmd' : 'next');
  console.log(`[run-server] Starting Next.js production server on port ${selectedPort}...`);
  
  const child = spawn(nextBin, ['start', '-p', String(selectedPort)], {
    cwd: __dirname,
    stdio: ['ignore', 'inherit', 'inherit'],
    shell: true,
    env: { ...process.env, PORT: String(selectedPort) }
  });

  child.on('error', (err) => {
    console.error('[run-server] Spawn error:', err);
    setTimeout(start, 3000);
  });

  child.on('exit', (code, signal) => {
    console.log(`[run-server] Next.js exited with code ${code}, signal ${signal}`);
    console.log('[run-server] Restarting Next.js in 2 seconds...');
    setTimeout(start, 2000);
  });
}

start();
