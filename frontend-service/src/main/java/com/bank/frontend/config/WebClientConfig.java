package com.bank.frontend.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.reactive.function.client.WebClient;

@Configuration
public class WebClientConfig {

    @Value("${banking.core-service.base-url}")
    private String coreServiceUrl;

    @Value("${banking.transaction-service.base-url}")
    private String transactionServiceUrl;

    @Bean("coreWebClient")
    public WebClient coreWebClient(WebClient.Builder builder) {
        return builder
            .baseUrl(coreServiceUrl)
            .defaultHeader("Content-Type", "application/json")
            .build();
    }

    @Bean("transactionWebClient")
    public WebClient transactionWebClient(WebClient.Builder builder) {
        return builder
            .baseUrl(transactionServiceUrl)
            .defaultHeader("Content-Type", "application/json")
            .build();
    }
}
