"""Solana Anchor program — transparent prize pool on-chain.

Flow:
  enter_stage(entry_fee) → 12% platform vault · 88% prize pool vault
  finalize_stage(winners[10]) → auto distribute pool to top 10

See docs/SOLANA_CONTRACT.md for full specification.
"""

use anchor_lang::prelude::*;
use anchor_lang::system_program;

declare_id!("Foot1111111111111111111111111111111111111");

/// Platform fee: 12% (1200 basis points). Prize pool: 88%.
pub const PLATFORM_FEE_BPS: u64 = 1200;
pub const BPS_DENOMINATOR: u64 = 10_000;

/// Transparent top-10 prize weights (basis points, sum = 10000)
pub const RANK_WEIGHTS_BPS: [u64; 10] = [2000, 1500, 1200, 1000, 800, 800, 700, 700, 600, 700];

#[program]
pub mod footino {
    use super::*;

    pub fn initialize_platform(ctx: Context<InitializePlatform>, fee_bps: u16) -> Result<()> {
        require!(fee_bps as u64 <= 2000, FootinoError::FeeTooHigh);
        let platform = &mut ctx.accounts.platform;
        platform.authority = ctx.accounts.authority.key();
        platform.treasury = ctx.accounts.treasury.key();
        platform.fee_bps = fee_bps;
        platform.total_stages = 0;
        platform.bump = ctx.bumps.platform;
        Ok(())
    }

    pub fn create_stage(
        ctx: Context<CreateStage>,
        stage_index: u64,
        entry_fee_lamports: u64,
        ends_at: i64,
    ) -> Result<()> {
        require!(entry_fee_lamports > 0, FootinoError::InvalidAmount);
        let stage = &mut ctx.accounts.stage;
        stage.platform = ctx.accounts.platform.key();
        stage.stage_index = stage_index;
        stage.entry_fee = entry_fee_lamports;
        stage.ends_at = ends_at;
        stage.pool_lamports = 0;
        stage.participant_count = 0;
        stage.status = StageStatus::Open as u8;
        stage.bump = ctx.bumps.stage;

        let platform = &mut ctx.accounts.platform;
        platform.total_stages = platform.total_stages.checked_add(1).unwrap();
        Ok(())
    }

    /// User enters stage — 12% to treasury, 88% to pool vault PDA
    pub fn enter_stage(ctx: Context<EnterStage>) -> Result<()> {
        let stage = &mut ctx.accounts.stage;
        require!(stage.status == StageStatus::Open as u8, FootinoError::StageClosed);
        require!(
            Clock::get()?.unix_timestamp < stage.ends_at,
            FootinoError::StageExpired
        );

        let fee = stage.entry_fee;
        let platform_share = fee
            .checked_mul(PLATFORM_FEE_BPS)
            .unwrap()
            .checked_div(BPS_DENOMINATOR)
            .unwrap();
        let pool_share = fee.checked_sub(platform_share).unwrap();

        // User → treasury (platform 12%)
        system_program::transfer(
            CpiContext::new(
                ctx.accounts.system_program.to_account_info(),
                system_program::Transfer {
                    from: ctx.accounts.user.to_account_info(),
                    to: ctx.accounts.treasury.to_account_info(),
                },
            ),
            platform_share,
        )?;

        // User → pool vault (88%)
        system_program::transfer(
            CpiContext::new(
                ctx.accounts.system_program.to_account_info(),
                system_program::Transfer {
                    from: ctx.accounts.user.to_account_info(),
                    to: ctx.accounts.pool_vault.to_account_info(),
                },
            ),
            pool_share,
        )?;

        stage.pool_lamports = stage.pool_lamports.checked_add(pool_share).unwrap();
        stage.participant_count = stage.participant_count.checked_add(1).unwrap();
        Ok(())
    }

    /// Oracle (platform authority) finalizes — distributes pool to top 10 wallets
    pub fn finalize_stage(ctx: Context<FinalizeStage>, winner_pubkeys: [Pubkey; 10]) -> Result<()> {
        let stage = &mut ctx.accounts.stage;
        require!(stage.status == StageStatus::Open as u8, FootinoError::StageClosed);
        require!(
            Clock::get()?.unix_timestamp >= stage.ends_at,
            FootinoError::StageNotEnded
        );

        let pool_balance = ctx.accounts.pool_vault.lamports();
        require!(pool_balance > 0, FootinoError::EmptyPool);

        let mut distributed: u64 = 0;
        for i in 0..10 {
            let share = pool_balance
                .checked_mul(RANK_WEIGHTS_BPS[i])
                .unwrap()
                .checked_div(BPS_DENOMINATOR)
                .unwrap();
            if share == 0 {
                continue;
            }
            **ctx.accounts.pool_vault.to_account_info().try_borrow_mut_lamports()? -= share;
            **ctx.accounts.winner_accounts[i].to_account_info().try_borrow_mut_lamports()? += share;
            distributed = distributed.checked_add(share).unwrap();
        }

        // Remainder dust → treasury
        let remainder = pool_balance.checked_sub(distributed).unwrap_or(0);
        if remainder > 0 {
            **ctx.accounts.pool_vault.to_account_info().try_borrow_mut_lamports()? -= remainder;
            **ctx.accounts.treasury.to_account_info().try_borrow_mut_lamports()? += remainder;
        }

        stage.status = StageStatus::Finalized as u8;
        stage.pool_lamports = 0;
        Ok(())
    }
}

#[derive(Accounts)]
pub struct InitializePlatform<'info> {
    #[account(mut)]
    pub authority: Signer<'info>,
    /// CHECK: treasury wallet receives 12% platform fees
    pub treasury: AccountInfo<'info>,
    #[account(
        init,
        payer = authority,
        space = 8 + Platform::INIT_SPACE,
        seeds = [b"platform"],
        bump
    )]
    pub platform: Account<'info, Platform>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct CreateStage<'info> {
    #[account(mut, has_one = authority @ FootinoError::Unauthorized)]
    pub platform: Account<'info, Platform>,
    pub authority: Signer<'info>,
    #[account(
        init,
        payer = authority,
        space = 8 + StageAccount::INIT_SPACE,
        seeds = [b"stage", platform.key().as_ref(), &platform.total_stages.to_le_bytes()],
        bump
    )]
    pub stage: Account<'info, StageAccount>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct EnterStage<'info> {
    #[account(mut)]
    pub stage: Account<'info, StageAccount>,
    #[account(mut)]
    pub user: Signer<'info>,
    /// CHECK: platform treasury
    #[account(mut)]
    pub treasury: AccountInfo<'info>,
    /// CHECK: pool vault PDA
    #[account(
        mut,
        seeds = [b"pool", stage.key().as_ref()],
        bump
    )]
    pub pool_vault: AccountInfo<'info>,
    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct FinalizeStage<'info> {
    #[account(has_one = authority @ FootinoError::Unauthorized)]
    pub platform: Account<'info, Platform>,
    pub authority: Signer<'info>,
    #[account(mut)]
    pub stage: Account<'info, StageAccount>,
    /// CHECK: pool vault
    #[account(
        mut,
        seeds = [b"pool", stage.key().as_ref()],
        bump
    )]
    pub pool_vault: AccountInfo<'info>,
    /// CHECK: treasury for dust
    #[account(mut)]
    pub treasury: AccountInfo<'info>,
    /// CHECK: 10 winner wallets — validated off-chain by oracle
    pub winner_accounts: [AccountInfo<'info>; 10],
}

#[account]
#[derive(InitSpace)]
pub struct Platform {
    pub authority: Pubkey,
    pub treasury: Pubkey,
    pub fee_bps: u16,
    pub total_stages: u64,
    pub bump: u8,
}

#[account]
#[derive(InitSpace)]
pub struct StageAccount {
    pub platform: Pubkey,
    pub stage_index: u64,
    pub entry_fee: u64,
    pub pool_lamports: u64,
    pub participant_count: u64,
    pub ends_at: i64,
    pub status: u8,
    pub bump: u8,
}

#[repr(u8)]
pub enum StageStatus {
    Open = 0,
    Finalized = 1,
}

#[error_code]
pub enum FootinoError {
    #[msg("Unauthorized")]
    Unauthorized,
    #[msg("Fee too high (max 20%)")]
    FeeTooHigh,
    #[msg("Invalid amount")]
    InvalidAmount,
    #[msg("Stage is closed")]
    StageClosed,
    #[msg("Stage not ended yet")]
    StageNotEnded,
    #[msg("Stage expired")]
    StageExpired,
    #[msg("Pool is empty")]
    EmptyPool,
}
