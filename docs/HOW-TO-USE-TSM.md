# 📱 **HOW TO USE TSM TELEGRAM SESSION MANAGER**

**Simple Guide for Using TSM to Manage Your Telegram Accounts**

---

## 🎯 **WHAT IS TSM?**

**TSM (Telegram Session Manager)** lets you:
- **Manage multiple Telegram accounts** on one computer
- **Switch between accounts instantly** (<5 seconds)
- **Control desktop Telegram from your phone**
- **Backup all your Telegram sessions securely**
- **Share Telegram accounts** with your team (up to 5 people)

**Security**: Uses **YubiKey hardware** + **zero-knowledge proofs** (no biometric authentication)

---

## 🚀 **QUICK START GUIDE**

### **Step 1: Install TSM**
```bash
# Start TSM backend server
cd production
./deploy_telegram_integration.sh
```

**What this does**: Starts the secure TSM server that manages Telegram sessions

### **Step 2: Install Android App**
1. **Download**: `production_apk/tsm-5user-production-v1.0.0.apk`
2. **Install**: Enable "Unknown sources" if needed
3. **Open**: TSM app on Android device with NFC

### **Step 3: Get Your YubiKey Ready**
- **Need**: YubiKey 5 series device
- **Setup**: Configure for HMAC-SHA1 (default setting)
- **Test**: Ensure NFC works with your Android device

---

## 📱 **BASIC USAGE**

### **Import Your First Telegram Account**
1. **Open Telegram Desktop** with the account you want to manage
2. **Open TSM Android app**
3. **Tap "Import Telegram Account"**
4. **Enter account name** (e.g., "My Personal Telegram")
5. **Authenticate with YubiKey** (hold near phone's NFC)
6. **Done!** Your Telegram session is now managed by TSM

### **Switch Between Telegram Accounts**
1. **Open TSM Android app**
2. **See list of your Telegram accounts** with profile photos
3. **Tap the account** you want to switch to
4. **Authenticate with YubiKey** (hold near phone)
5. **Wait 3-5 seconds** for desktop Telegram to switch
6. **Done!** Desktop Telegram now uses the selected account

### **Add More Telegram Accounts**
1. **In Telegram Desktop**: Log in to a different account
2. **In TSM app**: Tap "Import" and give it a name
3. **Authenticate**: Use YubiKey to secure the import
4. **Repeat**: Import up to 100 accounts per user

---

## 👥 **TEAM USAGE (5 USERS, 500 SESSIONS)**

### **Multi-User Setup**
- **5 people** can use TSM together
- **Each person** can manage **100 Telegram accounts**
- **Total capacity**: **500 Telegram sessions** for the team
- **Shared access**: Team members can share corporate Telegram accounts

### **Team Account Management**
1. **Personal Accounts**: Each user imports their own Telegram accounts
2. **Shared Accounts**: Import business/corporate Telegram accounts
3. **Role Access**: Control which team members access which accounts
4. **Collaborative Switching**: Anyone can switch to authorized accounts

---

## 🔐 **SECURITY FEATURES**

### **YubiKey Authentication**
- **Required for all operations**: Import, switch, backup, export
- **Hardware security**: Cannot be hacked or duplicated
- **NFC or USB**: Works with Android NFC or computer USB
- **No biometric authentication**: YubiKey only for security

### **Zero-Knowledge Privacy**
- **Session verification**: Prove you own sessions without exposing content
- **Privacy preservation**: Server never sees your Telegram data
- **Encrypted storage**: All sessions encrypted with post-quantum crypto
- **No plaintext**: Telegram session files never written unencrypted

### **Enterprise Security**
- **Post-quantum encryption**: Future-proof against quantum computers
- **Encrypted backup**: All backups protected with hardware-grade encryption
- **Audit logging**: Complete history of all operations
- **Attack surface minimization**: Production security hardening

---

## 🛠️ **SYSTEM REQUIREMENTS**

### **Hardware Requirements**
- **Computer**: Windows/macOS/Linux with 8GB+ RAM
- **Android Device**: Android 8.0+ with NFC capability
- **YubiKey**: YubiKey 5 series (5C, 5Ci, or 5 NFC)
- **Storage**: 100GB+ for 500 Telegram sessions
- **Network**: Internet connection for Telegram API

### **Software Requirements**
- **Telegram Desktop**: Installed with at least one logged-in account
- **Docker**: For running TSM backend server
- **TSM Android App**: Installed on NFC-capable Android device

---

## 📊 **SYSTEM LIMITS**

### **User Limits**
- **Maximum Users**: 5 people can use TSM
- **Sessions per User**: 100 Telegram accounts each
- **Total Sessions**: 500 Telegram accounts maximum
- **Concurrent Operations**: Optimized for 5-user collaborative access

### **Performance Targets**
- **Session Switching**: <5 seconds desktop Telegram account switch
- **Mobile Control**: <2 seconds Android → desktop command execution
- **Authentication**: <3 seconds YubiKey + ZK proof validation
- **Memory Usage**: <30GB for 500 concurrent Telegram sessions

---

## 🔧 **TROUBLESHOOTING**

### **Common Issues**

#### **YubiKey Problems**
- **Not Detected**: Enable NFC on Android, check YubiKey battery
- **Authentication Failed**: Try USB connection, ensure YubiKey configured
- **Timeout**: YubiKey operations timeout after 30 seconds

#### **Telegram Problems**
- **Won't Switch**: Check if Telegram Desktop is running
- **Import Failed**: Ensure Telegram Desktop has active logged-in session
- **Session Corrupt**: Use TSM backup/recovery feature

#### **Android App Problems**
- **Can't Connect**: Check if TSM backend server is running
- **No Accounts**: Import at least one Telegram session first
- **Sync Issues**: Check network connection to TSM server

### **Getting Help**
1. **Check Monitoring**: `production/monitoring_dashboard.sh`
2. **Review Logs**: Check `production/logs/` for error details
3. **Restart Services**: `./deploy_telegram_integration.sh` to restart
4. **Check Status**: Use Android app to see system status

---

## 🎉 **WHAT MAKES TSM SPECIAL**

### **Unique Features**
1. **Hardware Security**: Only Telegram manager requiring YubiKey authentication
2. **Zero-Knowledge Privacy**: Server never sees your Telegram data
3. **500-Session Capacity**: Massive collaborative Telegram account management
4. **Mobile Remote Control**: Control desktop from Android securely
5. **Post-Quantum Security**: Future-proof encryption for all data

### **Perfect For**
- **Businesses**: Manage corporate Telegram accounts securely
- **Power Users**: Handle dozens of personal Telegram accounts
- **Teams**: Collaborative management of shared Telegram accounts
- **Security-Conscious**: Hardware-backed authentication for all access
- **Future-Proof**: Quantum-resistant encryption protection

---

## 🚀 **READY TO USE**

**TSM is now a complete, functional Telegram session manager ready for production use.**

**Start using TSM**:
1. **Deploy backend**: `./production/deploy_telegram_integration.sh`
2. **Install Android app**: From `production_apk/`
3. **Import first account**: Use TSM app to import Telegram session
4. **Begin secure management**: Switch between accounts with YubiKey security

**TSM transforms Telegram session management with enterprise-grade security and collaborative capability!**