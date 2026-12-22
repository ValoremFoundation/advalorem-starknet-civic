use starknet::ContractAddress;

#[starknet::interface]
pub trait IERC20<TContractState> {
    fn transfer(ref self: TContractState, recipient: ContractAddress, amount: u256) -> bool;
    fn transfer_from(
        ref self: TContractState, sender: ContractAddress, recipient: ContractAddress, amount: u256
    ) -> bool;
}

#[starknet::interface]
pub trait IValoremCivicVault<TContractState> {
    /// Deposit asset into a civic pool_id; auto-mints a portable Stakeholder NFT in the same tx.
    fn deposit(ref self: TContractState, pool_id: felt252, amount: u256) -> u256;
    /// Move an existing Stakeholder NFT's weight to another pool_id without unstaking or dumping.
    fn reallocate_nft(ref self: TContractState, token_id: u256, new_pool_id: felt252);
    /// Withdraw principal after 6-month cliff, enforcing anti-whale per-epoch cap and 2% fee.
    fn withdraw(ref self: TContractState, token_id: u256, amount: u256);
    /// Read views
    fn get_nft_owner(self: @TContractState, token_id: u256) -> ContractAddress;
    fn get_nft_pool(self: @TContractState, token_id: u256) -> felt252;
    fn get_nft_principal(self: @TContractState, token_id: u256) -> u256;
    fn get_nft_unlock_time(self: @TContractState, token_id: u256) -> u64;
    fn get_total_nfts(self: @TContractState) -> u256;
}

#[starknet::contract]
pub mod ValoremCivicVault {
    use super::{IERC20Dispatcher, IERC20DispatcherTrait, IValoremCivicVault};
    use starknet::{ContractAddress, get_caller_address, get_contract_address, get_block_timestamp};
    use starknet::storage::{
        Map, StorageMapReadAccess, StorageMapWriteAccess, StoragePointerReadAccess,
        StoragePointerWriteAccess
    };

    const BPS_DENOM: u256 = 10000;
    const FEE_BPS: u256 = 200; // 2.00% protocol fee -> AdValorem owner wallet
    const EPOCH_SECS: u64 = 86400; // 1-day anti-whale epoch window

    #[storage]
    struct Storage {
        asset: ContractAddress,
        fee_recipient: ContractAddress,
        cliff_seconds: u64,
        max_withdraw_bps_per_epoch: u256,
        next_token_id: u256,
        nft_owner: Map<u256, ContractAddress>,
        nft_pool: Map<u256, felt252>,
        nft_principal: Map<u256, u256>,
        nft_unlock_time: Map<u256, u64>,
        pool_tvl: Map<felt252, u256>,
        epoch_withdrawn: Map<(u256, u64), u256>,
    }

    #[event]
    #[derive(Drop, starknet::Event)]
    enum Event {
        DepositedAndMinted: DepositedAndMinted,
        NftReallocated: NftReallocated,
        Withdrawn: Withdrawn,
    }

    #[derive(Drop, starknet::Event)]
    struct DepositedAndMinted {
        #[key]
        token_id: u256,
        #[key]
        owner: ContractAddress,
        pool_id: felt252,
        amount: u256,
        unlock_time: u64,
    }

    #[derive(Drop, starknet::Event)]
    struct NftReallocated {
        #[key]
        token_id: u256,
        old_pool_id: felt252,
        new_pool_id: felt252,
    }

    #[derive(Drop, starknet::Event)]
    struct Withdrawn {
        #[key]
        token_id: u256,
        owner: ContractAddress,
        net_amount: u256,
        fee_amount: u256,
    }

    #[constructor]
    fn constructor(
        ref self: ContractState,
        asset: ContractAddress,
        fee_recipient: ContractAddress,
        cliff_seconds: u64,
        max_withdraw_bps_per_epoch: u256,
    ) {
        self.asset.write(asset);
        self.fee_recipient.write(fee_recipient);
        self.cliff_seconds.write(cliff_seconds);
        self.max_withdraw_bps_per_epoch.write(max_withdraw_bps_per_epoch);
        self.next_token_id.write(1);
    }

    #[abi(embed_v0)]
    impl ValoremCivicVaultImpl of IValoremCivicVault<ContractState> {
        fn deposit(ref self: ContractState, pool_id: felt252, amount: u256) -> u256 {
            assert(amount > 0, 'AMOUNT_ZERO');
            let caller = get_caller_address();
            let this = get_contract_address();

            // Pull underlying asset (STRK / USDC / RWA) into vault
            let token = IERC20Dispatcher { contract_address: self.asset.read() };
            let ok = token.transfer_from(caller, this, amount);
            assert(ok, 'TRANSFER_FROM_FAILED');

            // Auto-mint portable Stakeholder NFT in the exact same transaction
            let token_id = self.next_token_id.read();
            self.next_token_id.write(token_id + 1);

            let unlock_time = get_block_timestamp() + self.cliff_seconds.read();
            self.nft_owner.write(token_id, caller);
            self.nft_pool.write(token_id, pool_id);
            self.nft_principal.write(token_id, amount);
            self.nft_unlock_time.write(token_id, unlock_time);

            let prev_tvl = self.pool_tvl.read(pool_id);
            self.pool_tvl.write(pool_id, prev_tvl + amount);

            self.emit(DepositedAndMinted { token_id, owner: caller, pool_id, amount, unlock_time });
            token_id
        }

        fn reallocate_nft(ref self: ContractState, token_id: u256, new_pool_id: felt252) {
            let caller = get_caller_address();
            assert(self.nft_owner.read(token_id) == caller, 'NOT_NFT_OWNER');

            let old_pool = self.nft_pool.read(token_id);
            assert(old_pool != new_pool_id, 'SAME_POOL');

            let principal = self.nft_principal.read(token_id);
            self.pool_tvl.write(old_pool, self.pool_tvl.read(old_pool) - principal);
            self.pool_tvl.write(new_pool_id, self.pool_tvl.read(new_pool_id) + principal);
            self.nft_pool.write(token_id, new_pool_id);

            self.emit(NftReallocated { token_id, old_pool_id: old_pool, new_pool_id });
        }

        fn withdraw(ref self: ContractState, token_id: u256, amount: u256) {
            let caller = get_caller_address();
            assert(self.nft_owner.read(token_id) == caller, 'NOT_NFT_OWNER');
            assert(amount > 0, 'AMOUNT_ZERO');

            let now = get_block_timestamp();
            assert(now >= self.nft_unlock_time.read(token_id), 'CLIFF_LOCKED');

            let principal = self.nft_principal.read(token_id);
            assert(amount <= principal, 'INSUFFICIENT_PRINCIPAL');

            // Anti-whale per-epoch withdrawal cap
            let epoch = now / EPOCH_SECS;
            let already = self.epoch_withdrawn.read((token_id, epoch));
            let cap = (principal * self.max_withdraw_bps_per_epoch.read()) / BPS_DENOM;
            assert(already + amount <= cap || cap == 0, 'ANTI_WHALE_CAP_EXCEEDED');
            self.epoch_withdrawn.write((token_id, epoch), already + amount);

            self.nft_principal.write(token_id, principal - amount);
            let pool_id = self.nft_pool.read(token_id);
            self.pool_tvl.write(pool_id, self.pool_tvl.read(pool_id) - amount);

            let fee = (amount * FEE_BPS) / BPS_DENOM;
            let net = amount - fee;

            let token = IERC20Dispatcher { contract_address: self.asset.read() };
            if fee > 0 {
                assert(token.transfer(self.fee_recipient.read(), fee), 'FEE_TRANSFER_FAILED');
            }
            assert(token.transfer(caller, net), 'WITHDRAW_TRANSFER_FAILED');

            self.emit(Withdrawn { token_id, owner: caller, net_amount: net, fee_amount: fee });
        }

        fn get_nft_owner(self: @ContractState, token_id: u256) -> ContractAddress {
            self.nft_owner.read(token_id)
        }

        fn get_nft_pool(self: @ContractState, token_id: u256) -> felt252 {
            self.nft_pool.read(token_id)
        }

        fn get_nft_principal(self: @ContractState, token_id: u256) -> u256 {
            self.nft_principal.read(token_id)
        }

        fn get_nft_unlock_time(self: @ContractState, token_id: u256) -> u64 {
            self.nft_unlock_time.read(token_id)
        }

        fn get_total_nfts(self: @ContractState) -> u256 {
            self.next_token_id.read() - 1
        }
    }
}
