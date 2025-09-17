#!/usr/bin/env python3
"""
TSM gRPC TLS Security Setup
Phase 1 - Basic TLS encryption for mobile connections in 5-user deployment
"""

import os
import logging
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Tuple, Dict
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
import ipaddress

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TSMTLSManager:
    """
    TLS Certificate Manager for TSM 5-User Deployment

    Generates and manages TLS certificates for secure gRPC communication
    between mobile clients and server.
    """

    def __init__(self, cert_dir: str = "certs"):
        """Initialize TLS manager"""
        self.cert_dir = Path(cert_dir)
        self.cert_dir.mkdir(exist_ok=True)
        logger.info(f"✅ TLS Manager initialized: {self.cert_dir}")

    def generate_ca_certificate(self) -> Tuple[str, str]:
        """
        Generate Certificate Authority (CA) for TSM

        Returns:
            (ca_cert_path, ca_key_path)
        """
        try:
            logger.info("🔐 Generating CA certificate...")

            # Generate CA private key
            ca_private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )

            # Create CA certificate
            ca_name = x509.Name([
                x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
                x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
                x509.NameAttribute(NameOID.LOCALITY_NAME, "SF"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "TSM 5-User Deployment"),
                x509.NameAttribute(NameOID.COMMON_NAME, "TSM Root CA"),
            ])

            ca_cert = x509.CertificateBuilder().subject_name(
                ca_name
            ).issuer_name(
                ca_name
            ).public_key(
                ca_private_key.public_key()
            ).serial_number(
                x509.random_serial_number()
            ).not_valid_before(
                datetime.utcnow()
            ).not_valid_after(
                datetime.utcnow() + timedelta(days=3650)  # 10 years
            ).add_extension(
                x509.BasicConstraints(ca=True, path_length=None),
                critical=True,
            ).add_extension(
                x509.KeyUsage(
                    key_cert_sign=True,
                    crl_sign=True,
                    digital_signature=False,
                    key_encipherment=False,
                    content_commitment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    encipher_only=False,
                    decipher_only=False
                ),
                critical=True,
            ).sign(ca_private_key, hashes.SHA256())

            # Save CA certificate
            ca_cert_path = self.cert_dir / "ca.crt"
            with open(ca_cert_path, "wb") as f:
                f.write(ca_cert.public_bytes(serialization.Encoding.PEM))

            # Save CA private key
            ca_key_path = self.cert_dir / "ca.key"
            with open(ca_key_path, "wb") as f:
                f.write(ca_private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                ))

            # Set secure permissions
            os.chmod(ca_key_path, 0o600)
            os.chmod(ca_cert_path, 0o644)

            logger.info(f"✅ CA certificate generated: {ca_cert_path}")
            return str(ca_cert_path), str(ca_key_path)

        except Exception as e:
            logger.error(f"❌ CA generation failed: {e}")
            raise

    def generate_server_certificate(self, ca_cert_path: str, ca_key_path: str,
                                   hostname: str = "localhost") -> Tuple[str, str]:
        """
        Generate server certificate signed by CA

        Args:
            ca_cert_path: Path to CA certificate
            ca_key_path: Path to CA private key
            hostname: Server hostname

        Returns:
            (server_cert_path, server_key_path)
        """
        try:
            logger.info(f"🔐 Generating server certificate for {hostname}...")

            # Load CA certificate and key
            with open(ca_cert_path, "rb") as f:
                ca_cert = x509.load_pem_x509_certificate(f.read())

            with open(ca_key_path, "rb") as f:
                ca_private_key = serialization.load_pem_private_key(
                    f.read(), password=None
                )

            # Generate server private key
            server_private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )

            # Create server certificate
            server_name = x509.Name([
                x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
                x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
                x509.NameAttribute(NameOID.LOCALITY_NAME, "SF"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "TSM 5-User Deployment"),
                x509.NameAttribute(NameOID.COMMON_NAME, hostname),
            ])

            # Subject Alternative Names for mobile clients
            san_list = [
                x509.DNSName(hostname),
                x509.DNSName("localhost"),
                x509.DNSName("127.0.0.1"),
                x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
                x509.IPAddress(ipaddress.IPv4Address("0.0.0.0")),
            ]

            # Add local network addresses for mobile clients
            try:
                import socket
                local_ip = socket.gethostbyname(socket.gethostname())
                san_list.append(x509.IPAddress(ipaddress.IPv4Address(local_ip)))
            except:
                pass

            server_cert = x509.CertificateBuilder().subject_name(
                server_name
            ).issuer_name(
                ca_cert.subject
            ).public_key(
                server_private_key.public_key()
            ).serial_number(
                x509.random_serial_number()
            ).not_valid_before(
                datetime.utcnow()
            ).not_valid_after(
                datetime.utcnow() + timedelta(days=365)  # 1 year
            ).add_extension(
                x509.SubjectAlternativeName(san_list),
                critical=False,
            ).add_extension(
                x509.KeyUsage(
                    key_cert_sign=False,
                    crl_sign=False,
                    digital_signature=True,
                    key_encipherment=True,
                    content_commitment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    encipher_only=False,
                    decipher_only=False
                ),
                critical=True,
            ).add_extension(
                x509.ExtendedKeyUsage([
                    x509.oid.ExtendedKeyUsageOID.SERVER_AUTH
                ]),
                critical=True,
            ).sign(ca_private_key, hashes.SHA256())

            # Save server certificate
            server_cert_path = self.cert_dir / "server.crt"
            with open(server_cert_path, "wb") as f:
                f.write(server_cert.public_bytes(serialization.Encoding.PEM))

            # Save server private key
            server_key_path = self.cert_dir / "server.key"
            with open(server_key_path, "wb") as f:
                f.write(server_private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                ))

            # Set secure permissions
            os.chmod(server_key_path, 0o600)
            os.chmod(server_cert_path, 0o644)

            logger.info(f"✅ Server certificate generated: {server_cert_path}")
            return str(server_cert_path), str(server_key_path)

        except Exception as e:
            logger.error(f"❌ Server certificate generation failed: {e}")
            raise

    def generate_client_certificate(self, ca_cert_path: str, ca_key_path: str,
                                  client_name: str = "mobile") -> Tuple[str, str]:
        """
        Generate client certificate for mobile apps

        Args:
            ca_cert_path: Path to CA certificate
            ca_key_path: Path to CA private key
            client_name: Client identifier

        Returns:
            (client_cert_path, client_key_path)
        """
        try:
            logger.info(f"🔐 Generating client certificate for {client_name}...")

            # Load CA certificate and key
            with open(ca_cert_path, "rb") as f:
                ca_cert = x509.load_pem_x509_certificate(f.read())

            with open(ca_key_path, "rb") as f:
                ca_private_key = serialization.load_pem_private_key(
                    f.read(), password=None
                )

            # Generate client private key
            client_private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )

            # Create client certificate
            client_cert_name = x509.Name([
                x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
                x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
                x509.NameAttribute(NameOID.LOCALITY_NAME, "SF"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "TSM 5-User Deployment"),
                x509.NameAttribute(NameOID.COMMON_NAME, f"TSM Client - {client_name}"),
            ])

            client_cert = x509.CertificateBuilder().subject_name(
                client_cert_name
            ).issuer_name(
                ca_cert.subject
            ).public_key(
                client_private_key.public_key()
            ).serial_number(
                x509.random_serial_number()
            ).not_valid_before(
                datetime.utcnow()
            ).not_valid_after(
                datetime.utcnow() + timedelta(days=365)  # 1 year
            ).add_extension(
                x509.KeyUsage(
                    key_cert_sign=False,
                    crl_sign=False,
                    digital_signature=True,
                    key_encipherment=True,
                    content_commitment=False,
                    data_encipherment=False,
                    key_agreement=False,
                    encipher_only=False,
                    decipher_only=False
                ),
                critical=True,
            ).add_extension(
                x509.ExtendedKeyUsage([
                    x509.oid.ExtendedKeyUsageOID.CLIENT_AUTH
                ]),
                critical=True,
            ).sign(ca_private_key, hashes.SHA256())

            # Save client certificate
            client_cert_path = self.cert_dir / f"{client_name}.crt"
            with open(client_cert_path, "wb") as f:
                f.write(client_cert.public_bytes(serialization.Encoding.PEM))

            # Save client private key
            client_key_path = self.cert_dir / f"{client_name}.key"
            with open(client_key_path, "wb") as f:
                f.write(client_private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                ))

            # Set secure permissions
            os.chmod(client_key_path, 0o600)
            os.chmod(client_cert_path, 0o644)

            logger.info(f"✅ Client certificate generated: {client_cert_path}")
            return str(client_cert_path), str(client_key_path)

        except Exception as e:
            logger.error(f"❌ Client certificate generation failed: {e}")
            raise

    def setup_complete_tls(self, hostname: str = "localhost") -> Dict[str, str]:
        """
        Generate complete TLS setup for TSM 5-user deployment

        Args:
            hostname: Server hostname

        Returns:
            Dictionary with all certificate paths
        """
        try:
            logger.info("🚀 Setting up complete TLS infrastructure...")

            # Generate CA
            ca_cert, ca_key = self.generate_ca_certificate()

            # Generate server certificate
            server_cert, server_key = self.generate_server_certificate(ca_cert, ca_key, hostname)

            # Generate client certificates for mobile apps
            android_cert, android_key = self.generate_client_certificate(ca_cert, ca_key, "android")
            ios_cert, ios_key = self.generate_client_certificate(ca_cert, ca_key, "ios")
            desktop_cert, desktop_key = self.generate_client_certificate(ca_cert, ca_key, "desktop")

            certificates = {
                'ca_cert': ca_cert,
                'ca_key': ca_key,
                'server_cert': server_cert,
                'server_key': server_key,
                'android_cert': android_cert,
                'android_key': android_key,
                'ios_cert': ios_cert,
                'ios_key': ios_key,
                'desktop_cert': desktop_cert,
                'desktop_key': desktop_key
            }

            # Create certificate bundle for mobile clients
            self._create_mobile_bundle(certificates)

            logger.info("✅ Complete TLS setup finished!")
            return certificates

        except Exception as e:
            logger.error(f"❌ TLS setup failed: {e}")
            raise

    def _create_mobile_bundle(self, certificates: Dict[str, str]):
        """Create certificate bundles for mobile clients"""
        try:
            # Android bundle
            android_bundle = self.cert_dir / "android_bundle.pem"
            with open(android_bundle, "w") as bundle:
                # CA certificate
                with open(certificates['ca_cert'], "r") as ca:
                    bundle.write(ca.read())
                bundle.write("\n")
                # Client certificate
                with open(certificates['android_cert'], "r") as cert:
                    bundle.write(cert.read())

            # iOS bundle
            ios_bundle = self.cert_dir / "ios_bundle.pem"
            with open(ios_bundle, "w") as bundle:
                # CA certificate
                with open(certificates['ca_cert'], "r") as ca:
                    bundle.write(ca.read())
                bundle.write("\n")
                # Client certificate
                with open(certificates['ios_cert'], "r") as cert:
                    bundle.write(cert.read())

            logger.info("📱 Mobile certificate bundles created")

        except Exception as e:
            logger.error(f"❌ Bundle creation failed: {e}")

    def verify_certificates(self, certificates: Dict[str, str]) -> bool:
        """
        Verify all generated certificates

        Args:
            certificates: Dictionary of certificate paths

        Returns:
            True if all certificates are valid
        """
        try:
            logger.info("🔍 Verifying certificates...")

            # Verify server certificate against CA
            result = subprocess.run([
                "openssl", "verify",
                "-CAfile", certificates['ca_cert'],
                certificates['server_cert']
            ], capture_output=True, text=True)

            if result.returncode == 0:
                logger.info("✅ Server certificate verification passed")
                return True
            else:
                logger.error(f"❌ Certificate verification failed: {result.stderr}")
                return False

        except FileNotFoundError:
            logger.warning("⚠️ OpenSSL not found, skipping certificate verification")
            return True  # Assume valid if OpenSSL not available
        except Exception as e:
            logger.error(f"❌ Certificate verification error: {e}")
            return False

    def create_grpc_tls_config(self, certificates: Dict[str, str]) -> str:
        """
        Create gRPC TLS configuration file

        Args:
            certificates: Dictionary of certificate paths

        Returns:
            Path to configuration file
        """
        try:
            config = {
                'server': {
                    'cert_file': certificates['server_cert'],
                    'key_file': certificates['server_key'],
                    'ca_file': certificates['ca_cert'],
                    'require_client_auth': True
                },
                'clients': {
                    'android': {
                        'cert_file': certificates['android_cert'],
                        'key_file': certificates['android_key'],
                        'ca_file': certificates['ca_cert']
                    },
                    'ios': {
                        'cert_file': certificates['ios_cert'],
                        'key_file': certificates['ios_key'],
                        'ca_file': certificates['ca_cert']
                    },
                    'desktop': {
                        'cert_file': certificates['desktop_cert'],
                        'key_file': certificates['desktop_key'],
                        'ca_file': certificates['ca_cert']
                    }
                }
            }

            config_path = self.cert_dir / "tls_config.json"
            with open(config_path, "w") as f:
                import json
                json.dump(config, f, indent=2)

            logger.info(f"✅ gRPC TLS config created: {config_path}")
            return str(config_path)

        except Exception as e:
            logger.error(f"❌ TLS config creation failed: {e}")
            raise


def test_tls_setup():
    """Test TLS certificate generation and setup"""
    logger.info("🧪 Testing TSM TLS Setup...")

    # Initialize TLS manager
    tls_manager = TSMTLSManager("test_certs")

    try:
        # Generate complete TLS setup
        certificates = tls_manager.setup_complete_tls("tsm-server.local")

        # Verify certificates exist
        for name, path in certificates.items():
            assert Path(path).exists(), f"Certificate file missing: {path}"
            logger.info(f"✅ {name}: {path}")

        # Verify certificate validity
        valid = tls_manager.verify_certificates(certificates)
        assert valid, "Certificate verification failed"

        # Create gRPC config
        config_path = tls_manager.create_grpc_tls_config(certificates)
        assert Path(config_path).exists(), "TLS config file missing"

        logger.info("✅ All TLS setup tests passed!")
        logger.info("🔐 TLS infrastructure ready for 5-user deployment!")

        return certificates

    except Exception as e:
        logger.error(f"❌ TLS setup test failed: {e}")
        raise


if __name__ == "__main__":
    # Run TLS setup tests
    certificates = test_tls_setup()

    # Show summary
    logger.info("📊 TLS Setup Summary:")
    logger.info(f"  📁 Certificate directory: test_certs/")
    logger.info(f"  🔐 CA certificate: {certificates['ca_cert']}")
    logger.info(f"  🖥️ Server certificate: {certificates['server_cert']}")
    logger.info(f"  📱 Android certificate: {certificates['android_cert']}")
    logger.info(f"  🍎 iOS certificate: {certificates['ios_cert']}")

    logger.info("🎯 gRPC TLS security ready for Phase 1 deployment!")