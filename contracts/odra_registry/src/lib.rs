use odra::prelude::*;

/// Emitted whenever a node's IP address is registered or updated.
#[odra::event]
pub struct AddressUpdated {
    pub public_key: String,
    pub ip: String,
}

/// On-chain registry mapping Casper validator public keys to their node IP addresses.
/// Written by the daemon after x402 payment is verified and failover node is live.
#[odra::module(events = [AddressUpdated])]
pub struct NodeRegistry {
    nodes: Mapping<String, String>,
}

#[odra::module]
impl NodeRegistry {
    /// Register or update the IP address for a given validator public key.
    pub fn set_node_address(&mut self, public_key: String, ip: String) {
        self.nodes.set(&public_key, ip.clone());
        self.env().emit_event(AddressUpdated {
            public_key,
            ip,
        });
    }

    /// Return the registered IP for the given public key, or empty string if unknown.
    pub fn get_node_address(&self, public_key: String) -> String {
        self.nodes.get_or_default(&public_key)
    }
}

#[cfg(test)]
mod tests {
    use super::NodeRegistryHostRef;
    use odra::host::{Deployer, NoArgs};

    #[test]
    fn set_and_get_node_address() {
        let env = odra_test::env();
        let mut reg = NodeRegistryHostRef::deploy(&env, NoArgs);

        let key = "01abc123".to_string();
        let ip = "192.168.1.100".to_string();

        reg.set_node_address(key.clone(), ip.clone());
        assert_eq!(reg.get_node_address(key), ip);
    }

    #[test]
    fn unknown_key_returns_empty() {
        let env = odra_test::env();
        let reg = NodeRegistryHostRef::deploy(&env, NoArgs);

        assert_eq!(reg.get_node_address("unknown".to_string()), String::new());
    }
}
