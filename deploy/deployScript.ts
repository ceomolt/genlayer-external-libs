/**
 * Deployment script for GenLayer External API Libraries
 * 
 * Deploys all library contracts to the GenLayer network.
 * Run with: genlayer deploy
 */

import { GenLayerClient, createAccount } from 'genlayer-js';
import { localnet, studionet, testnet } from 'genlayer-js/chains';

// Contract imports
import WeatherContract from '../contracts/libs/weather.py';
import PriceFeedContract from '../contracts/libs/pricefeed.py';
import SocialMediaContract from '../contracts/libs/social.py';
import KeyVaultContract from '../contracts/libs/keyvault.py';
import PromptBuilderContract from '../contracts/libs/prompt_builder.py';
import WorkflowEngineContract from '../contracts/libs/workflow_engine.py';

async function main() {
    // Connect to network
    const client = new GenLayerClient({
        chain: studionet, // Change to testnet for production
    });

    const account = createAccount();
    console.log('Deploying with account:', account.address);

    // Deploy contracts in order
    console.log('\n📦 Deploying External API Libraries...\n');

    // 1. Deploy KeyVault first (other contracts will reference it)
    console.log('1️⃣ Deploying KeyVault Contract...');
    const keyvault = await client.deploy({
        account,
        contract: KeyVaultContract,
        args: [],
    });
    console.log('   ✅ KeyVault deployed at:', keyvault.address);

    // 2. Deploy Weather Contract
    console.log('2️⃣ Deploying Weather Contract...');
    const weather = await client.deploy({
        account,
        contract: WeatherContract,
        args: ['wttr'], // Default provider
    });
    console.log('   ✅ Weather deployed at:', weather.address);

    // 3. Deploy PriceFeed Contract
    console.log('3️⃣ Deploying PriceFeed Contract...');
    const pricefeed = await client.deploy({
        account,
        contract: PriceFeedContract,
        args: [],
    });
    console.log('   ✅ PriceFeed deployed at:', pricefeed.address);

    // 4. Deploy Social Media Contract
    console.log('4️⃣ Deploying Social Media Contract...');
    const social = await client.deploy({
        account,
        contract: SocialMediaContract,
        args: [],
    });
    console.log('   ✅ Social Media deployed at:', social.address);

    // 5. Deploy PromptBuilder Contract
    console.log('5️⃣ Deploying PromptBuilder Contract...');
    const promptBuilder = await client.deploy({
        account,
        contract: PromptBuilderContract,
        args: [],
    });
    console.log('   ✅ PromptBuilder deployed at:', promptBuilder.address);

    // 6. Deploy WorkflowEngine Contract
    console.log('6️⃣ Deploying WorkflowEngine Contract...');
    const workflowEngine = await client.deploy({
        account,
        contract: WorkflowEngineContract,
        args: [],
    });
    console.log('   ✅ WorkflowEngine deployed at:', workflowEngine.address);

    // 7. Configure WorkflowEngine with other contract addresses
    console.log('\n🔧 Configuring WorkflowEngine...');
    await client.writeContract({
        account,
        address: workflowEngine.address,
        functionName: 'set_contract_addresses',
        args: [
            weather.address,
            pricefeed.address,
            social.address,
            keyvault.address,
        ],
    });
    console.log('   ✅ WorkflowEngine configured with library addresses');

    // Print deployment summary
    console.log('\n' + '='.repeat(60));
    console.log('🎉 DEPLOYMENT COMPLETE');
    console.log('='.repeat(60));
    console.log('\n📋 Contract Addresses:');
    console.log('─'.repeat(60));
    console.log(`KeyVault:        ${keyvault.address}`);
    console.log(`Weather:         ${weather.address}`);
    console.log(`PriceFeed:       ${pricefeed.address}`);
    console.log(`Social Media:    ${social.address}`);
    console.log(`PromptBuilder:   ${promptBuilder.address}`);
    console.log(`WorkflowEngine:  ${workflowEngine.address}`);
    console.log('─'.repeat(60));
    console.log('\n💡 Save these addresses for your frontend integration.');
    console.log('📖 See README.md for usage examples.\n');

    // Save addresses to .env file
    const envContent = `
# GenLayer External API Libraries - Contract Addresses
# Generated: ${new Date().toISOString()}

NEXT_PUBLIC_KEYVAULT_ADDRESS=${keyvault.address}
NEXT_PUBLIC_WEATHER_ADDRESS=${weather.address}
NEXT_PUBLIC_PRICEFEED_ADDRESS=${pricefeed.address}
NEXT_PUBLIC_SOCIAL_ADDRESS=${social.address}
NEXT_PUBLIC_PROMPT_BUILDER_ADDRESS=${promptBuilder.address}
NEXT_PUBLIC_WORKFLOW_ENGINE_ADDRESS=${workflowEngine.address}

# Network Configuration
NEXT_PUBLIC_GENLAYER_RPC_URL=https://studio.genlayer.com
NEXT_PUBLIC_CHAIN=studionet
`;

    // Write to .env file
    const fs = require('fs');
    fs.writeFileSync('.env', envContent.trim());
    console.log('💾 Contract addresses saved to .env file');
}

main()
    .then(() => process.exit(0))
    .catch((error) => {
        console.error('❌ Deployment failed:', error);
        process.exit(1);
    });
