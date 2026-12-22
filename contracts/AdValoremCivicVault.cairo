use starknet::ContractAddress;

#[starknet::interface]
pub trait IERC20<TContractState> {
    fn transfer(ref self: TContractState, recipient: ContractAddress, amount: u256) -> bool;
    fn transfer_from(
        ref self: TContractState, sender: ContractAddress, recipient: ContractAddress, amount: u256
    ) -> bool;
}

#[starknet::interface]
pub trait IAdValoremCivicVault<TContractState> {
    // Civic Vault Core
    fn deposit(ref self: TContractState, pool_id: felt252, amount: u256) -> u256;
    fn reallocate_nft(ref self: TContractState, token_id: u256, new_pool_id: felt252);
    fn withdraw(ref self: TContractState, token_id: u256, amount: u256);
    fn set_soulbound(ref self: TContractState, token_id: u256, is_soulbound: bool);

    // Standard ERC-721 + Metadata + SRC5 + ERC-2981 (All Starknet Marketplaces)
    fn supports_interface(self: @TContractState, interface_id: felt252) -> bool;
    fn name(self: @TContractState) -> ByteArray;
    fn symbol(self: @TContractState) -> ByteArray;
    fn token_uri(self: @TContractState, token_id: u256) -> ByteArray;
    fn balance_of(self: @TContractState, account: ContractAddress) -> u256;
    fn owner_of(self: @TContractState, token_id: u256) -> ContractAddress;
    fn get_approved(self: @TContractState, token_id: u256) -> ContractAddress;
    fn is_approved_for_all(self: @TContractState, owner: ContractAddress, operator: ContractAddress) -> bool;
    fn approve(ref self: TContractState, to: ContractAddress, token_id: u256);
    fn set_approval_for_all(ref self: TContractState, operator: ContractAddress, approved: bool);
    fn transfer_from(ref self: TContractState, from: ContractAddress, to: ContractAddress, token_id: u256);
    fn safe_transfer_from(
        ref self: TContractState, from: ContractAddress, to: ContractAddress, token_id: u256, data: Span<felt252>
    );
    fn royalty_info(self: @TContractState, token_id: u256, sale_price: u256) -> (ContractAddress, u256);

    // Vault Views
    fn get_nft_owner(self: @TContractState, token_id: u256) -> ContractAddress;
    fn get_nft_pool(self: @TContractState, token_id: u256) -> felt252;
    fn get_nft_principal(self: @TContractState, token_id: u256) -> u256;
    fn get_nft_unlock_time(self: @TContractState, token_id: u256) -> u64;
    fn get_total_nfts(self: @TContractState) -> u256;
}

#[starknet::contract]
pub mod AdValoremCivicVault {
    use super::{IERC20Dispatcher, IERC20DispatcherTrait, IAdValoremCivicVault};
    use starknet::{ContractAddress, get_caller_address, get_contract_address, get_block_timestamp};
    use starknet::storage::{
        Map, StorageMapReadAccess, StorageMapWriteAccess, StoragePointerReadAccess,
        StoragePointerWriteAccess
    };
    use core::num::traits::Zero;

    const FEE_BPS: u256 = 200; // 2.00% fee & 2.00% ERC-2981 secondary royalty
    const BPS_DENOM: u256 = 10000;
    const EPOCH_SECONDS: u64 = 86400;

    #[storage]
    struct Storage {
        asset: ContractAddress,
        fee_recipient: ContractAddress,
        cliff_seconds: u64,
        max_withdraw_bps_per_epoch: u256,
        total_deposited: u256,
        next_token_id: u256,
        balances: Map<ContractAddress, u256>,
        nft_owner: Map<u256, ContractAddress>,
        nft_approved: Map<u256, ContractAddress>,
        operator_approvals: Map<(ContractAddress, ContractAddress), bool>,
        nft_soulbound: Map<u256, bool>,
        nft_pool: Map<u256, felt252>,
        nft_principal: Map<u256, u256>,
        nft_unlock_time: Map<u256, u64>,
        pool_tvl: Map<felt252, u256>,
        epoch_withdrawn: Map<u64, u256>,
    }

    #[event]
    #[derive(Drop, starknet::Event)]
    enum Event {
        Transfer: Transfer,
        Approval: Approval,
        ApprovalForAll: ApprovalForAll,
        DepositedAndMinted: DepositedAndMinted,
        NftReallocated: NftReallocated,
        Withdrawn: Withdrawn,
    }

    #[derive(Drop, starknet::Event)]
    struct Transfer {
        #[key]
        from: ContractAddress,
        #[key]
        to: ContractAddress,
        #[key]
        token_id: u256,
    }

    #[derive(Drop, starknet::Event)]
    struct Approval {
        #[key]
        owner: ContractAddress,
        #[key]
        approved: ContractAddress,
        #[key]
        token_id: u256,
    }

    #[derive(Drop, starknet::Event)]
    struct ApprovalForAll {
        #[key]
        owner: ContractAddress,
        #[key]
        operator: ContractAddress,
        approved: bool,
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
    impl AdValoremCivicVaultImpl of IAdValoremCivicVault<ContractState> {
        fn deposit(ref self: ContractState, pool_id: felt252, amount: u256) -> u256 {
            assert(amount > 0, 'AMOUNT_ZERO');
            let caller = get_caller_address();
            let this = get_contract_address();
            let token = IERC20Dispatcher { contract_address: self.asset.read() };
            assert(token.transfer_from(caller, this, amount), 'TRANSFER_FROM_FAILED');

            let token_id = self.next_token_id.read();
            self.next_token_id.write(token_id + 1);

            let unlock = get_block_timestamp() + self.cliff_seconds.read();
            self.nft_owner.write(token_id, caller);
            self.balances.write(caller, self.balances.read(caller) + 1);
            self.nft_pool.write(token_id, pool_id);
            self.nft_principal.write(token_id, amount);
            self.nft_unlock_time.write(token_id, unlock);
            self.total_deposited.write(self.total_deposited.read() + amount);
            self.pool_tvl.write(pool_id, self.pool_tvl.read(pool_id) + amount);

            let zero: ContractAddress = Zero::zero();
            self.emit(Transfer { from: zero, to: caller, token_id });
            self.emit(DepositedAndMinted { token_id, owner: caller, pool_id, amount, unlock_time: unlock });
            token_id
        }

        fn reallocate_nft(ref self: ContractState, token_id: u256, new_pool_id: felt252) {
            let caller = get_caller_address();
            assert(self.nft_owner.read(token_id) == caller, 'NOT_NFT_OWNER');
            let old_pool = self.nft_pool.read(token_id);
            let principal = self.nft_principal.read(token_id);
            self.pool_tvl.write(old_pool, self.pool_tvl.read(old_pool) - principal);
            self.pool_tvl.write(new_pool_id, self.pool_tvl.read(new_pool_id) + principal);
            self.nft_pool.write(token_id, new_pool_id);
            self.emit(NftReallocated { token_id, old_pool_id: old_pool, new_pool_id });
        }

        fn withdraw(ref self: ContractState, token_id: u256, amount: u256) {
            let caller = get_caller_address();
            assert(self.nft_owner.read(token_id) == caller, 'NOT_NFT_OWNER');
            assert(get_block_timestamp() >= self.nft_unlock_time.read(token_id), 'CLIFF_LOCKED');
            let principal = self.nft_principal.read(token_id);
            assert(amount > 0 && amount <= principal, 'INVALID_AMOUNT');

            let epoch = get_block_timestamp() / EPOCH_SECONDS;
            let tvl = self.total_deposited.read();
            let max_epoch = (tvl * self.max_withdraw_bps_per_epoch.read()) / BPS_DENOM;
            let used = self.epoch_withdrawn.read(epoch);
            assert(used + amount <= max_epoch || tvl <= amount, 'EPOCH_CAP_EXCEEDED');
            self.epoch_withdrawn.write(epoch, used + amount);

            let fee = (amount * FEE_BPS) / BPS_DENOM;
            let net = amount - fee;

            self.nft_principal.write(token_id, principal - amount);
            let pool_id = self.nft_pool.read(token_id);
            self.pool_tvl.write(pool_id, self.pool_tvl.read(pool_id) - amount);
            self.total_deposited.write(tvl - amount);

            let token = IERC20Dispatcher { contract_address: self.asset.read() };
            if fee > 0 {
                assert(token.transfer(self.fee_recipient.read(), fee), 'FEE_TRANSFER_FAILED');
            }
            assert(token.transfer(caller, net), 'NET_TRANSFER_FAILED');
            self.emit(Withdrawn { token_id, owner: caller, net_amount: net, fee_amount: fee });
        }

        fn set_soulbound(ref self: ContractState, token_id: u256, is_soulbound: bool) {
            assert(get_caller_address() == self.fee_recipient.read(), 'ONLY_ADMIN');
            self.nft_soulbound.write(token_id, is_soulbound);
        }

        // SRC5: ISRC5 (0x01ffc9a7), IERC721 (0x80ac58cd), IERC721Metadata (0x5b5e139f), IERC2981 (0x2a55205a)
        fn supports_interface(self: @ContractState, interface_id: felt252) -> bool {
            interface_id == 0x01ffc9a7
                || interface_id == 0x80ac58cd
                || interface_id == 0x5b5e139f
                || interface_id == 0x2a55205a
        }

        fn name(self: @ContractState) -> ByteArray {
            "AdValorem Civic Stakeholder"
        }

        fn symbol(self: @ContractState) -> ByteArray {
            "avCIVIC"
        }

        fn token_uri(self: @ContractState, token_id: u256) -> ByteArray {
            "https://starknet.advalorem.io/civic/metadata.json"
        }

        fn balance_of(self: @ContractState, account: ContractAddress) -> u256 {
            self.balances.read(account)
        }

        fn owner_of(self: @ContractState, token_id: u256) -> ContractAddress {
            self.nft_owner.read(token_id)
        }

        fn get_approved(self: @ContractState, token_id: u256) -> ContractAddress {
            self.nft_approved.read(token_id)
        }

        fn is_approved_for_all(self: @ContractState, owner: ContractAddress, operator: ContractAddress) -> bool {
            self.operator_approvals.read((owner, operator))
        }

        fn approve(ref self: ContractState, to: ContractAddress, token_id: u256) {
            let owner = self.nft_owner.read(token_id);
            let caller = get_caller_address();
            assert(caller == owner || self.operator_approvals.read((owner, caller)), 'NOT_AUTHORIZED');
            self.nft_approved.write(token_id, to);
            self.emit(Approval { owner, approved: to, token_id });
        }

        fn set_approval_for_all(ref self: ContractState, operator: ContractAddress, approved: bool) {
            let caller = get_caller_address();
            self.operator_approvals.write((caller, operator), approved);
            self.emit(ApprovalForAll { owner: caller, operator, approved });
        }

        fn transfer_from(ref self: ContractState, from: ContractAddress, to: ContractAddress, token_id: u256) {
            assert(!self.nft_soulbound.read(token_id), 'SOULBOUND_NON_TRANSFERABLE');
            let owner = self.nft_owner.read(token_id);
            assert(owner == from, 'FROM_NOT_OWNER');
            let caller = get_caller_address();
            assert(
                caller == owner
                    || caller == self.nft_approved.read(token_id)
                    || self.operator_approvals.read((owner, caller)),
                'NOT_APPROVED'
            );
            let zero: ContractAddress = Zero::zero();
            self.nft_approved.write(token_id, zero);
            self.nft_owner.write(token_id, to);
            self.balances.write(from, self.balances.read(from) - 1);
            self.balances.write(to, self.balances.read(to) + 1);
            self.emit(Transfer { from, to, token_id });
        }

        fn safe_transfer_from(
            ref self: ContractState, from: ContractAddress, to: ContractAddress, token_id: u256, data: Span<felt252>
        ) {
            self.transfer_from(from, to, token_id);
        }

        fn royalty_info(self: @ContractState, token_id: u256, sale_price: u256) -> (ContractAddress, u256) {
            (self.fee_recipient.read(), (sale_price * FEE_BPS) / BPS_DENOM)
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
