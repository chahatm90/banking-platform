package com.bank.transaction.service;

import com.bank.transaction.exception.InsufficientFundsException;
import com.bank.transaction.exception.ResourceNotFoundException;
import com.bank.transaction.exception.ServiceException;
import com.bank.transaction.model.Transaction;
import com.bank.transaction.repository.TransactionRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import java.math.BigDecimal;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Service
@Transactional
public class TransactionService {

    private static final Logger log = LoggerFactory.getLogger(TransactionService.class);

    private final TransactionRepository transactionRepository;
    private final WebClient bankingCoreWebClient;

    public TransactionService(TransactionRepository transactionRepository,
                               WebClient bankingCoreWebClient) {
        this.transactionRepository = transactionRepository;
        this.bankingCoreWebClient = bankingCoreWebClient;
    }

    public Transaction deposit(Long accountId, BigDecimal amount, String description) {
        log.info("Processing deposit of {} to account {}", amount, accountId);
        validateAccount(accountId);
        updateBalance(accountId, amount);

        Transaction tx = Transaction.builder()
            .referenceNumber(generateReference())
            .transactionType(Transaction.TransactionType.DEPOSIT)
            .targetAccountId(accountId)
            .amount(amount)
            .status(Transaction.TransactionStatus.COMPLETED)
            .description(description)
            .build();

        return transactionRepository.save(tx);
    }

    public Transaction withdraw(Long accountId, BigDecimal amount, String description) {
        log.info("Processing withdrawal of {} from account {}", amount, accountId);
        validateAccount(accountId);
        updateBalance(accountId, amount.negate());

        Transaction tx = Transaction.builder()
            .referenceNumber(generateReference())
            .transactionType(Transaction.TransactionType.WITHDRAWAL)
            .sourceAccountId(accountId)
            .amount(amount)
            .status(Transaction.TransactionStatus.COMPLETED)
            .description(description)
            .build();

        return transactionRepository.save(tx);
    }

    public Transaction transfer(Long fromAccountId, Long toAccountId,
                                BigDecimal amount, String description) {
        log.info("Processing transfer of {} from account {} to account {}",
                 amount, fromAccountId, toAccountId);
        validateAccount(fromAccountId);
        validateAccount(toAccountId);
        updateBalance(fromAccountId, amount.negate());
        updateBalance(toAccountId, amount);

        Transaction tx = Transaction.builder()
            .referenceNumber(generateReference())
            .transactionType(Transaction.TransactionType.TRANSFER)
            .sourceAccountId(fromAccountId)
            .targetAccountId(toAccountId)
            .amount(amount)
            .status(Transaction.TransactionStatus.COMPLETED)
            .description(description)
            .build();

        return transactionRepository.save(tx);
    }

    @Transactional(readOnly = true)
    public List<Transaction> getTransactionsByAccount(Long accountId) {
        return transactionRepository.findByAccountId(accountId);
    }

    private void validateAccount(Long accountId) {
        try {
            bankingCoreWebClient.get()
                .uri("/api/accounts/{id}", accountId)
                .retrieve()
                .toBodilessEntity()
                .block();
        } catch (WebClientResponseException ex) {
            if (ex.getStatusCode() == HttpStatus.NOT_FOUND) {
                throw new ResourceNotFoundException("Account not found: " + accountId);
            }
            throw new ServiceException("Failed to validate account: " + ex.getMessage());
        }
    }

    private void updateBalance(Long accountId, BigDecimal amount) {
        try {
            Map<String, BigDecimal> body = new HashMap<>();
            body.put("amount", amount);
            bankingCoreWebClient.put()
                .uri("/api/accounts/{id}/balance", accountId)
                .bodyValue(body)
                .retrieve()
                .toBodilessEntity()
                .block();
        } catch (WebClientResponseException ex) {
            if (ex.getStatusCode().value() == 422) {
                throw new InsufficientFundsException(
                    "Insufficient funds in account: " + accountId);
            }
            throw new ServiceException("Failed to update balance: " + ex.getMessage());
        }
    }

    private String generateReference() {
        return "TXN" + UUID.randomUUID()
            .toString().replace("-", "").substring(0, 15).toUpperCase();
    }
}
