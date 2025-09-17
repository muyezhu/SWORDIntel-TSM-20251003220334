#!/usr/bin/env python3
"""
TSM Simple Storage Factory - 5-User Deployment
Replaces complex distributed storage with simple local storage
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from storage_simple import TSMSimpleStorage, StorageBackend


class StorageFactory:
    """
    Simplified storage factory for 5-user deployment
    Eliminates distributed storage complexity
    """

    @staticmethod
    def create_storage(storage_type: str = "local", **kwargs) -> StorageBackend:
        """
        Create storage backend (simplified)

        Args:
            storage_type: Only 'local' supported in 5-user deployment
            **kwargs: Storage configuration

        Returns:
            StorageBackend instance
        """
        if storage_type != "local":
            print(f"⚠️ Storage type '{storage_type}' not supported in 5-user deployment")
            print("   Using local storage instead")

        return StorageBackend()

    @staticmethod
    def list_available_backends() -> list:
        """List available storage backends"""
        return ["local"]

    @staticmethod
    def get_default_backend() -> StorageBackend:
        """Get default storage backend for 5-user deployment"""
        return StorageBackend()


# Legacy compatibility
def create_storage_backend(backend_type: str = "local"):
    """Legacy function compatibility"""
    return StorageFactory.create_storage(backend_type)
