const os = require('node:os');
try { os.networkInterfaces() } catch { os.networkInterfaces=()=>({lo:[{family:'IPv4',address:'127.0.0.1',internal:true}]}); }
